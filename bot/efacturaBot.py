import asyncio
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict
from playwright.async_api import async_playwright, Browser, Page, BrowserContext

from Config import Config
from LoggerHandler import setup_logger
from LoginHandler import LoginHandler
from FacturaHandler import FacturaHandler
from downloadHandler import DownloadHandler

logger = setup_logger(__name__)

class EFacturaBot:
    def __init__(self):
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.login_handler: Optional[LoginHandler] = None
        self.factura_handler: Optional[FacturaHandler] = None
        self.download_handler: Optional[DownloadHandler] = None
        self.playwright = None
        self.downloads_path = None
    
    # async def initialize(self):
    #     """Inicializar con configuración mínima y funcional"""
    #     try:
    #         logger.info("Inicializando bot...")
            
    #         self.playwright = await async_playwright().start()
            
    #         # Configurar carpeta de descargas
    #         self.downloads_path = Path(Config.DOWNLOAD_PATH).absolute()
    #         self.downloads_path.mkdir(parents=True, exist_ok=True)
    #         logger.info(f"Carpeta de descargas: {self.downloads_path}")
            
    #         # Configuración para usar Chromium
    #         browser_args = [
    #             '--no-sandbox',
    #             '--disable-dev-shm-usage',
    #             '--disable-blink-features=AutomationControlled',
    #             '--disable-automation',
    #             '--disable-background-networking'
    #         ]
            
    #         # Lanzar Chromium
    #         self.browser = await self.playwright.chromium.launch(
    #             headless=Config.BROWSER_HEADLESS,
    #             args=browser_args
    #         )
            
    #         # Crear contexto con configuraciones anti-detección
    #         self.context = await self.browser.new_context(
    #             accept_downloads=True,
    #             viewport=Config.VIEWPORT,
    #             user_agent=Config.USER_AGENT,
    #             extra_http_headers=Config.HTTP_HEADERS
    #         )
            
    #         self.page = await self.context.new_page()
            
    #         # Configurar timeouts
    #         self.page.set_default_timeout(30000)
            
    #         # Inicializar handlers
    #         self.login_handler = LoginHandler(self.page)
    #         self.factura_handler = FacturaHandler(self.page)
    #         self.download_handler = DownloadHandler(self.page)
            
    #         logger.info("Bot inicializado correctamente")
            
    #     except Exception as e:
    #         logger.error(f"Error inicializando bot: {str(e)}")
    #         raise

    async def initialize(self):
        """Inicializar con configuración mínima y funcional"""
        try:
            logger.info("Inicializando bot...")
            
            self.playwright = await async_playwright().start()
            
            # Configurar carpeta de descargas
            self.downloads_path = Path(Config.DOWNLOAD_PATH).absolute()
            self.downloads_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Carpeta de descargas: {self.downloads_path}")
            
            # Configuración para usar Chrome
            chrome_executable_path = "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe"  # Ajusta la ruta según tu sistema
            browser_args = [
                '--no-sandbox',
                '--disable-dev-shm-usage',
                '--disable-blink-features=AutomationControlled'
            ]
            
            # Lanzar Chrome
            self.browser = await self.playwright.chromium.launch(
                executable_path=chrome_executable_path,  # Especifica la ruta a Chrome
                headless=Config.BROWSER_HEADLESS,
                args=browser_args
            )
            
            # Crear contexto
            self.context = await self.browser.new_context(
                accept_downloads=True,
                viewport=Config.VIEWPORT
            )
            
            self.page = await self.context.new_page()
            
            # Configurar timeouts
            self.page.set_default_timeout(30000)
            
            # Inicializar handlers
            self.login_handler = LoginHandler(self.page)
            self.factura_handler = FacturaHandler(self.page)
            self.download_handler = DownloadHandler(self.page)
            
            logger.info("Bot inicializado correctamente")
            
        except Exception as e:
            logger.error(f"Error inicializando bot: {str(e)}")
            raise

    async def login(self, username: str = None, password: str = None) -> bool:
        """Realizar login"""
        username = username or Config.USERNAME
        password = password or Config.PASSWORD
        
        if not username or not password:
            logger.error("Credenciales no proporcionadas")
            return False
        
        try:
            return await self.login_handler.login(username, password)
        except Exception as e:
            logger.error(f"Error en login: {str(e)}")
            return False

    async def search_facturas(self):
        """Hacer clic en buscar"""
        try:
            search_button = self.page.get_by_role('button', name='buscar')
            await search_button.wait_for(state="visible", timeout=10000)
            await search_button.click()
            await self.page.wait_for_load_state('networkidle')
            await self.page.wait_for_timeout(3000)
            return True
        except Exception as e:
            logger.error(f"Error en búsqueda: {str(e)}")
            return False
    
    async def download_facturas(self, fecha_inicio: str = None, fecha_fin: str = None, nit_emisor: str = None) -> Dict:
        """Descargar facturas usando fechas del Config si no se especifican"""
        try:
            # ========================================
            # USAR FECHAS DEL CONFIG SI NO SE ESPECIFICAN
            # ========================================
            if not fecha_inicio or not fecha_fin:
                logger.info("Usando fechas configuradas en Config...")
                fecha_info = Config.get_fecha_range_info()
                fecha_inicio = fecha_info['fecha_inicio']
                fecha_fin = fecha_info['fecha_fin']
                
                if fecha_info['es_automatico']:
                    logger.info(f"Fechas automáticas: últimos {Config.DIAS_ATRAS_DEFECTO} días")
                else:
                    logger.info(f"Fechas configuradas manualmente en Config")
            
            logger.info(f"Descargando facturas del {fecha_inicio} al {fecha_fin}")
            
            # Navegar a facturas
            if not await self.factura_handler.navigate_to_facturas():
                return {"success": False, "error": "No se pudo navegar a facturas"}
            
            # Configurar fechas
            await self.factura_handler.set_date_filter(fecha_inicio, fecha_fin)
            
            # Filtro opcional por NIT del emisor (Config.NIT_EMISOR o parámetro)
            await self.factura_handler.set_nit_emisor_filter(nit_emisor)
            
            # Buscar
            if not await self.factura_handler.search_facturas():
                return {"success": False, "error": "No se pudo realizar búsqueda"}
            
            # MANEJAR DESCARGAS DE FORMA SIMPLE
            downloads_completed = []
            
            def handle_download(download):
                downloads_completed.append(download)
                logger.info(f"Descarga detectada: {download.suggested_filename}")
            
            # Registrar listener
            self.page.on("download", handle_download)

            if Config.START_PAGE!=1:
                if not await self.factura_handler.navigate_to_page(Config.START_PAGE):
                    return {"success": False, "error": f"No se pudo navegar a la página {Config.START_PAGE}"}           
            
            try:
                # Ejecutar descarga
                download_result = await self.download_handler.download_all_facturas()
                
                
                # Esperar descargas
                logger.info("Esperando descargas...")
                await asyncio.sleep(15)  # Esperar más tiempo
                
                # Procesar descargas detectadas
                saved_files = []
                for download in downloads_completed:
                    try:
                        filename = download.suggested_filename or f"facturas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
                        if not filename.endswith('.zip'):
                            filename += '.zip'
                        
                        final_path = self.downloads_path / filename
                        await download.save_as(str(final_path))
                        
                        if final_path.exists():
                            saved_files.append({
                                'filename': filename,
                                'path': str(final_path),
                                'size': final_path.stat().st_size
                            })
                            
                    except Exception as e:
                        logger.error(f"Error guardando {filename}: {str(e)}")
                
                # Verificar también archivos recientes en carpeta
                recent_files = await self._check_recent_files()
                
                # Combinar resultados
                all_files = saved_files + [f for f in recent_files if f not in saved_files]
                
                if all_files:
                    return {
                        "success": True,
                        "downloaded": len(all_files),
                        "download_path": str(self.downloads_path),
                        "files": all_files,
                        "fecha_inicio": fecha_inicio,
                        "fecha_fin": fecha_fin
                    }
                else:
                    return {"success": False, "error": "No se descargaron archivos"}
                    
            finally:
                # Limpiar listener de forma segura
                try:
                    self.page.remove_listener("download", handle_download)
                except:
                    pass
                    
        except Exception as e:
            logger.error(f"Error en descarga de facturas: {str(e)}")
            return {"success": False, "error": str(e)}
        
    async def _check_recent_files(self) -> list:
        """Verificar archivos recientes"""
        try:
            recent_files = []
            current_time = datetime.now().timestamp()
            
            for file_path in self.downloads_path.glob('*'):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age < 600:  # 10 minutos
                        recent_files.append({
                            'filename': file_path.name,
                            'path': str(file_path),
                            'size': file_path.stat().st_size
                        })
            
            return recent_files
            
        except Exception as e:
            logger.error(f"Error verificando archivos: {str(e)}")
            return []
    
    async def close(self):
        """Cerrar navegador de forma segura"""
        try:
            if hasattr(self, 'page') and self.page:
                await self.page.close()
                logger.info("Página cerrada")
            
            if hasattr(self, 'context') and self.context:
                await self.context.close()
                logger.info("Contexto cerrado")
            
            if hasattr(self, 'browser') and self.browser:
                await self.browser.close()
                logger.info("Navegador cerrado")
            
            if hasattr(self, 'playwright') and self.playwright:
                await self.playwright.stop()
                logger.info("Playwright detenido")
                
        except Exception as e:
            logger.error(f"Error cerrando bot: {str(e)}")