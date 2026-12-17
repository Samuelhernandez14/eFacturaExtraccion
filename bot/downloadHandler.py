import asyncio
from pathlib import Path
from playwright.async_api import Page
from LoggerHandler import setup_logger
from Config import Config
from datetime import datetime

logger = setup_logger(__name__)

class DownloadHandler:
    """Manejador específico para descargas de facturas con descarga continua y click mejorado"""
    
    def __init__(self, page: Page):
        self.page = page
        self.download_path = Path(Config.DOWNLOAD_PATH)
        self.download_path.mkdir(parents=True, exist_ok=True)
        self.total_downloaded = 0
        self.batch_count = 0
        self.filename_prefix = None  # Búsqueda masiva: prefijo (nº documento) para no pisar archivos entre pestañas
        logger.info(f"DownloadHandler inicializado - Carpeta: {self.download_path}")
    
    async def setup_stealth_mode(self):
        """Configurar navegador para evitar detección de automatización"""
        try:
            logger.info("🥷 Configurando modo stealth...")
            
            await self.page.set_extra_http_headers({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
                'Accept-Encoding': 'gzip, deflate',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1'
            })
            
            #await self.page.set_viewport_size({"width": 1920, "height": 1080})
            
            await self.page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined,
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5],
                });
                Object.defineProperty(navigator, 'automation', {
                    get: () => undefined,
                });
                window.chrome = { runtime: {} };
            """)
            
            logger.info("✅ Modo stealth configurado")
            
        except Exception as e:
            logger.error(f"Error configurando stealth: {str(e)}")

    async def download_all_facturas(self) -> dict:
        """Método original para compatibilidad - redirige al nuevo método continuo"""
        logger.info("Usando método de descarga continua...")
        return await self.download_all_facturas_continuously()

    async def download_all_facturas_continuously(self) -> dict:
        """Descargar todas las facturas navegando por páginas secuencialmente"""
        try:        
            
            await self.setup_stealth_mode()
            pagina_incial= Config.START_PAGE
            all_downloaded_files = []
            current_page =pagina_incial
            max_pages = 500 
            
            while current_page <= max_pages:
                logger.info(f"📄 Procesando página {current_page}...")
                
                # Verificar si hay facturas disponibles en esta página
                if not await self._check_facturas_available():
                    logger.info(f"✅ No hay más facturas en página {current_page} - Descarga completada")
                    break
                
                # Realizar descarga de esta página
                page_result = await self._download_single_page(current_page)
                
                if not page_result["success"]:
                    logger.error(f"Error en página {current_page}: {page_result.get('error')}")
                    # Si falla la página actual, intentar siguiente
                    current_page += 1
                    continue
                
                # Agregar archivos descargados
                if page_result.get("files"):
                    all_downloaded_files.extend(page_result["files"])
                    logger.info(f"✅ Página {current_page} completada - {len(page_result['files'])} archivos")
                
                # Esperar antes de intentar navegar a la siguiente página
                await self._simulate_human_delay(3000, 5000)
                
                # Intentar navegar a la siguiente página
                next_page = current_page + 1
                logger.info(f"🔄 Intentando navegar de página {current_page} a página {next_page}")
                
                navigation_success = await self._navigate_to_next_page(next_page)
                
                if navigation_success:
                    logger.info(f"✅ Navegación exitosa a página {next_page}")
                    current_page = next_page  # Solo incrementar si la navegación fue exitosa
                else:
                    logger.info(f"🏁 No se pudo navegar a página {next_page} - Fin de páginas disponibles")
                    break
            
            self.total_downloaded = len(all_downloaded_files)
            logger.info(f"✅ Descarga continua completada - Total: {self.total_downloaded} archivos en {current_page} páginas")
            
            return {
                "success": True,
                "message": "Descarga continua completada exitosamente",
                "download_path": str(self.download_path),
                "downloaded": self.total_downloaded,
                "pages_processed": current_page,
                "files": all_downloaded_files
            }
            
        except Exception as e:
            logger.error(f"Error en descarga continua: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _verify_downloads(self) -> list:
        """Verificar archivos descargados recientemente"""
        try:
            recent_files = []
            current_time = datetime.now().timestamp()
            
            logger.info(f"Verificando archivos en: {self.download_path}")
            
            for file_path in self.download_path.glob('*'):
                if file_path.is_file():
                    file_age = current_time - file_path.stat().st_mtime
                    if file_age < 120:  # 2 minutos
                        recent_files.append({
                            'filename': file_path.name,
                            'path': str(file_path),
                            'size': file_path.stat().st_size,
                            'age_seconds': int(file_age)
                        })
            
            if recent_files:
                logger.info(f"✅ {len(recent_files)} archivos recientes encontrados:")
                for file in recent_files:
                    size_mb = file['size'] / (1024 * 1024)
                    logger.info(f"  📄 {file['filename']} ({size_mb:.2f} MB, {file['age_seconds']}s)")
            
            return recent_files
            
        except Exception as e:
            logger.error(f"Error verificando descargas: {str(e)}")
            return []


# Funciones de uso
    async def download_facturas_optimized(download_handler) -> dict:
        """Función original para compatibilidad"""
        try:
            logger.info("🚀 Iniciando descarga optimizada...")
            result = await download_handler.download_all_facturas()
            return result
            
        except Exception as e:
            logger.error(f"Error en descarga: {str(e)}")
            return {"success": False, "error": str(e)}

    async def download_facturas_continuously(download_handler) -> dict:
        """Función principal para descarga continua de facturas"""
        try:
            logger.info("🚀 Iniciando descarga continua optimizada...")
            result = await download_handler.download_all_facturas_continuously()
            return result
            
        except Exception as e:
            logger.error(f"Error en descarga continua: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _check_facturas_available(self) -> bool:
        """Verificar si hay facturas disponibles para seleccionar"""
        try:
            logger.info("🔍 Verificando disponibilidad de facturas...")
            
            # Esperar a que la página se cargue completamente
            await self.page.wait_for_load_state('networkidle', timeout=15000)
            await self._simulate_human_delay(2000, 3000)
            
            # Múltiples intentos para encontrar el enlace "Seleccionar todo"
            selectors_to_try = [
                # Diferentes formas de encontrar el enlace
                ('role', 'link', 'Seleccionar todo')
                ('text', 'Seleccionar todo') 
            ]
            
            for attempt in range(3):  # 3 intentos
                logger.info(f"Intento {attempt + 1}/3 de verificación...")
                
                for selector_type, *args in selectors_to_try:
                    try:
                        if selector_type == 'role':
                            element = self.page.get_by_role(args[0], name=args[1], exact=True)
                        elif selector_type == 'text':
                            element = self.page.get_by_text(args[0], exact=True)
                        elif selector_type == 'partial_text':
                            element = self.page.get_by_text(args[0])
                        elif selector_type == 'css':
                            element = self.page.locator(args[0])
                        
                        # Verificar si el elemento existe y está disponible
                        count = await element.count()
                        if count > 0:
                            is_visible = await element.first.is_visible()
                            is_enabled = await element.first.is_enabled()
                            
                            if is_visible and is_enabled:
                                logger.info(f"✅ Facturas disponibles - Encontrado con {selector_type}: {args}")
                                return True
                            else:
                                logger.debug(f"Elemento encontrado pero no disponible: visible={is_visible}, enabled={is_enabled}")
                        
                    except Exception as e:
                        logger.debug(f"Error con selector {selector_type} {args}: {str(e)}")
                        continue
                
                # Si no se encuentra en este intento, esperar un poco más
                if attempt < 2:
                    logger.info("No encontrado, esperando un poco más...")
                    await self._simulate_human_delay(2000, 3000)
            
            # Verificación adicional: buscar cualquier checkbox o enlace de facturas
            try:
                # Buscar checkboxes de facturas
                checkboxes = self.page.locator('input[type="checkbox"]')
                checkbox_count = await checkboxes.count()
                
                # Buscar enlaces que contengan "factura" o patrones similares
                factura_links = self.page.locator('a[href*="factura"], a[onclick*="factura"]')
                links_count = await factura_links.count()
                
                if checkbox_count > 0 or links_count > 0:
                    logger.info(f"✅ Facturas detectadas por elementos alternativos: checkboxes={checkbox_count}, links={links_count}")
                    return True
                    
            except Exception as e:
                logger.debug(f"Error en verificación alternativa: {e}")
            
            logger.warning("❌ No se encontraron facturas disponibles en esta página")
            return False
                
        except Exception as e:
            logger.error(f"Error verificando facturas disponibles: {str(e)}")
            # En caso de error, asumir que sí hay facturas para no interrumpir el flujo
            logger.info("⚠️ Error en verificación - Asumiendo que hay facturas disponibles")
            return True

    async def _download_single_page(self, page_number: int) -> dict:
        """Descargar facturas de una página específica siguiendo el flujo exacto"""
        try:
            logger.info(f"📥 Procesando página {page_number}")
            
            # 1. Seleccionar todo
            if not await self._select_all():
                return {"success": False, "error": "No se pudo seleccionar facturas"}
            
            # # 2. Configurar descarga (para páginas 2+ el orden es diferente)
            # if page_number == 1:
            #     # Página 1: setLinks → validSetLinks
            #     if not await self._configure_download_page1():
            #         return {"success": False, "error": "No se pudo configurar la descarga"}
            # else:
            #     # Página 2+: validSetLinks → setLinks → validSetLinks
            #     if not await self._configure_download_page2plus():
            #         return {"success": False, "error": "No se pudo configurar la descarga"}

            if not await self._configure_download_page2plus():
                    return {"success": False, "error": "No se pudo configurar la descarga"}
            
            # 3. Ejecutar descarga usando el método mejorado del primer código
            download_result = await self._start_download_improved()
            
            if not download_result["success"]:
                return {"success": False, "error": "No se pudo ejecutar la descarga"}
            
            # 4. Cerrar diálogo en iframe
            await self._close_dialog_in_iframe()
            
            # 5. Verificar archivos descargados
            downloaded_files = download_result.get("files", [])
            
            return {
                "success": True,
                "files": downloaded_files,
                "page": page_number
            }
            
        except Exception as e:
            logger.error(f"Error en página {page_number}: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _select_all(self) -> bool:
        """Seleccionar todas las facturas"""
        try:
            logger.info("✅ Seleccionando todas las facturas...")
            
            await self.page.wait_for_load_state('networkidle', timeout=30000)
            await self._simulate_human_delay()
            
            select_all_link = self.page.get_by_role('link', name='Seleccionar todo', exact=True)
            await select_all_link.wait_for(state="visible", timeout=10000)
            await self._human_like_click(select_all_link)
            await self._simulate_human_delay(2000, 3000)            
            
            return True
            
        except Exception as e:
            logger.error(f"Error seleccionando facturas: {str(e)}")
            return False

    async def _configure_download_page1(self) -> bool:
        """Configurar descarga para página 1: setLinks → validSetLinks"""
        try:
            
            # 1. Seleccionar opción en setLinks
            download_select = self.page.locator('#setLinks')
            await download_select.wait_for(state="visible", timeout=10000)
            await download_select.scroll_into_view_if_needed()
            await self._simulate_human_delay(500, 1000) 
            
            # 2. Click en validSetLinks
            validate_button = self.page.locator('input[name="validSetLinks"]')
            await validate_button.wait_for(state="visible", timeout=10000)
            await self._human_like_click(validate_button)
            
            logger.info("🔄 Botón validSetLinks presionado, esperando interface de descarga...")
            await self._wait_for_download_interface()          
           
            return True
            
        except Exception as e:
            logger.error(f"Error configurando descarga página 1: {str(e)}")
            return False

    async def _configure_download_page2plus(self) -> bool:
        """Configurar descarga para páginas 2+: validSetLinks → setLinks → validSetLinks"""
        try:
           
            await self._simulate_human_delay()
            
            # 1. Primer click en validSetLinks
            validate_button = self.page.locator('input[name="validSetLinks"]')
            await validate_button.wait_for(state="visible", timeout=10000)
            await self._human_like_click(validate_button)
            await self._simulate_human_delay(1000, 2000)
            
            # 2. Seleccionar opción en setLinks
            download_select = self.page.locator('#setLinks')
            await download_select.wait_for(state="visible", timeout=10000)
            await download_select.scroll_into_view_if_needed()
            await self._simulate_human_delay(500, 1000)
            
            await download_select.select_option('Descargar documento tributarios seleccionados')
            await self._simulate_human_delay(2000, 3000)
            
            # 3. Segundo click en validSetLinks
            await self._human_like_click(validate_button)
            
            logger.info("🔄 Segundo validSetLinks presionado, esperando interface de descarga...")
            await self._wait_for_download_interface()
            
            logger.info("✅ Descarga página 2+ configurada")
            return True
            
        except Exception as e:
            logger.error(f"Error configurando descarga página 2+: {str(e)}")
            return False

    async def _wait_for_download_interface(self):
        """Esperar a que la interfaz de descarga esté lista"""
        try:
            logger.info("⏳ Esperando interfaz de descarga...")
            
            await self.page.wait_for_load_state('networkidle', timeout=20000)
            
            await self.page.wait_for_function("""
                typeof descargarFacturas === 'function' || 
                document.querySelector('input[onclick*="descargarFacturas"]') !== null ||
                document.querySelector('iframe[name="IdialogoListFacts"]') !== null
            """, timeout=20000)
            
            await self._simulate_human_delay(3000, 5000)
            logger.info("✅ Interfaz de descarga lista")
            
        except Exception as e:
            logger.warning(f"Timeout esperando interfaz: {str(e)}")

    async def _start_download_improved(self) -> dict:
        """Método mejorado que combina ambos enfoques para el click de descarga"""
        try:
           
            
            completed_downloads = []
            
            async def handle_download(download):
                try:
                    suggested_name = download.suggested_filename
                    if not suggested_name or suggested_name == "download":
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        suggested_name = f"facturas_lote_{self.batch_count}_{timestamp}.zip"
                    
                    if not suggested_name.lower().endswith('.zip'):
                        suggested_name += '.zip'

                    if self.filename_prefix:
                        suggested_name = f"{self.filename_prefix}_{suggested_name}"
                    
                    final_path = self.download_path / suggested_name                   
                    
                    await download.save_as(str(final_path))
                    
                    if final_path.exists():
                        size_mb = final_path.stat().st_size / (1024 * 1024)
                        logger.info(f"✅ Guardado exitosamente: {final_path.name} ({size_mb:.2f} MB)")
                        completed_downloads.append({
                            'filename': suggested_name,
                            'path': str(final_path),
                            'size': final_path.stat().st_size
                        })
                    
                except Exception as e:
                    logger.error(f"Error procesando descarga: {str(e)}")
            
            # Configurar listener de descarga
            self.page.on("download", handle_download)
            
            try:
                # Usar el método de click personalizado del primer código
                success = await self._click_download_in_iframe()
                
                if not success:
                    logger.error("❌ No se pudo hacer click en el botón")
                    return {"success": False, "error": "Click fallido"}
                
                # Incrementar contador de lotes después del click exitoso
                self.batch_count += 1
                
                # Esperar descarga
                logger.info("⏳ Esperando que se complete la descarga...")
                
                wait_count = 0
                max_wait = 90
                
                while wait_count < max_wait:
                    if completed_downloads:
                        logger.info(f"✅ Descarga detectada después de {wait_count} segundos")
                        break
                    
                    await asyncio.sleep(1)
                    wait_count += 1
                    
                    if wait_count % 15 == 0:
                        logger.info(f"Esperando descarga... {wait_count}/{max_wait}s")
                
                if completed_downloads:
                    logger.info(f"✅ {len(completed_downloads)} archivos descargados exitosamente")
                    return {"success": True, "files": completed_downloads}
                else:
                    # Verificar archivos recientes como fallback
                    recent_files = await self._verify_downloads()
                    if recent_files:
                        return {"success": True, "files": recent_files}
                    else:
                        return {"success": False, "error": "No se detectaron descargas"}
                
            finally:
                try:
                    self.page.remove_listener("download", handle_download)
                except:
                    pass
                
        except Exception as e:
            logger.error(f"Error en descarga mejorada: {str(e)}")
            return {"success": False, "error": str(e)}

    async def _click_download_in_iframe(self) -> bool:
        """Método del primer código: Buscar y hacer click en el iframe que contiene el botón"""
        try:
                        
            frames = self.page.frames
            logger.info(f"Total frames encontrados: {len(frames)}")
            
            for i, frame in enumerate(frames):
                try:
                    logger.info(f"Verificando frame {i}: {frame.url}")
                    
                    # Buscar el botón específico
                    download_button = frame.locator('input[name="btnDescargar"]')
                    count = await download_button.count()
                    
                    if count > 0:
                        logger.info(f"✅ Botón de descarga encontrado en frame {i}")
                        
                        is_visible = await download_button.is_visible()
                        is_enabled = await download_button.is_enabled()
                        
                        logger.info(f"Estado: visible={is_visible}, enabled={is_enabled}")
                        
                        if is_visible and is_enabled:
                            # Método 1: Ejecutar función directamente en el frame
                            try:
                                function_result = await frame.evaluate("""
                                    () => {
                                        if (typeof descargarFacturas === 'function') {
                                            descargarFacturas();
                                            return true;
                                        }
                                        return false;
                                    }
                                """)
                                
                                if function_result:
                                    logger.info("✅ Función descargarFacturas ejecutada en frame")
                                    return True
                            except Exception as eval_error:
                                logger.warning(f"Error ejecutando función: {eval_error}")
                                pass
                            
                            # Método 2: Click humano en iframe
                            await download_button.scroll_into_view_if_needed()
                            await self._simulate_human_delay(300, 600)
                            await download_button.hover()
                            await self._simulate_human_delay(100, 300)
                            await download_button.click(force=True)
                            
                            logger.info("✅ Click en iframe realizado")
                            return True
                        else:
                            logger.warning(f"Botón en frame {i} no está disponible para click")
                
                except Exception as e:
                    logger.debug(f"Frame {i} error: {str(e)}")
                    continue
            
            logger.warning("❌ No se encontró botón clickeable en ningún iframe")
            return False
            
        except Exception as e:
            logger.error(f"Error buscando en iframes: {str(e)}")
            return False

    async def _navigate_to_next_page(self, page_number: int) -> bool:
        """Navegar a la siguiente página secuencialmente (2, 3, 4, etc.)"""
        try:
            logger.info(f"➡️ Navegando a página {page_number}")
            
            # Esperar a que la página esté completamente cargada
            await self.page.wait_for_load_state('networkidle', timeout=30000)            
            
            # Buscar el enlace de la página específica
            page_link = self.page.get_by_role('link', name=str(page_number))
            
            try:
                # Verificar si el enlace existe y es visible
                await page_link.wait_for(state="visible", timeout=10000)
                
                if await page_link.is_visible() and await page_link.is_enabled():                  
                    
                    # Hacer scroll si es necesario
                    await page_link.scroll_into_view_if_needed()
                   
                    
                    # Click en el enlace
                    await self._human_like_click(page_link)
                    
                    # Esperar a que se cargue la nueva página
                    await self.page.wait_for_load_state('networkidle', timeout=20000)
                    await self._simulate_human_delay(3000, 5000)
                    
                    logger.info(f"✅ Navegación a página {page_number} exitosa")
                    return True
                else:
                    logger.info(f"❌ Enlace a página {page_number} no está disponible")
                    return False
                    
            except Exception as e:
                logger.info(f"❌ No se pudo encontrar página {page_number}: {str(e)}")
                # CORECCIÓN: Verificar si realmente es la última página
                return await self._check_if_last_page()
                
        except Exception as e:
            logger.error(f"Error navegando a página {page_number}: {str(e)}")
            return False

    async def _check_if_last_page(self) -> bool:
        """Verificar si estamos en la última página disponible"""
        try:
            logger.info("🔍 Verificando si es la última página...")
            
            # Buscar indicadores de que no hay más páginas
            pagination_indicators = [
                'a[class*="next"][class*="disabled"]',  # Botón "siguiente" deshabilitado
                'span[class*="current"][class*="last"]',  # Indicador de última página
                '.pagination .disabled',  # Enlaces de paginación deshabilitados
                'a[href*="siguiente"][class*="disabled"]'  # Variantes de "siguiente"
            ]
            
            for indicator in pagination_indicators:
                try:
                    element = self.page.locator(indicator)
                    if await element.count() > 0:
                        logger.info(f"✅ Indicador de última página encontrado: {indicator}")
                        return False  # No hay más páginas - terminar ciclo
                except:
                    continue
            
            # Verificar si hay enlace a "Siguiente" o números de página mayores
            try:
                # Buscar cualquier enlace de paginación que indique más páginas
                next_indicators = [
                    self.page.get_by_role('link', name='Siguiente'),
                    self.page.get_by_role('link', name='>>'),
                    self.page.get_by_role('link', name='>')
                ]
                
                for next_link in next_indicators:
                    if await next_link.count() > 0:
                        if await next_link.is_visible() and await next_link.is_enabled():
                            logger.info("✅ Encontrado enlace 'Siguiente' activo - hay más páginas")
                            return False  # Hay más páginas pero no pudimos navegar - error
                        else:
                            logger.info("✅ Enlace 'Siguiente' deshabilitado - última página")
                            return False  # No hay más páginas - terminar ciclo
                
            except Exception as e:
                logger.debug(f"Error verificando enlaces 'Siguiente': {e}")
            
            # CORECCIÓN: Si llegamos aquí y no encontramos el enlace específico,
            # probablemente es porque no existe esa página
            logger.info("🏁 No se encontraron más páginas disponibles")
            return False  # No hay más páginas - terminar ciclo
            
        except Exception as e:
            logger.error(f"Error verificando última página: {str(e)}")
            return False  # En caso de error, terminar ciclo por seguridad

    async def _close_dialog_in_iframe(self) -> bool:
        """Cerrar el diálogo específicamente dentro del iframe después de la descarga"""
        try:
            logger.info("🔒 Cerrando diálogo en iframe...")
            await self._simulate_human_delay(2000, 3000)
            
            frames = self.page.frames           
            
            for i, frame in enumerate(frames):
                try:                
                    
                    # Buscar diferentes variantes del botón cerrar
                    close_selectors = [
                        'input[name="btnCerrar"]',
                        'button[onclick*="cerrar"]', 
                        'input[value="cerrar"]',
                        'button[name="btnCerrar"]',
                        'input[type="button"][value*="Cerrar"]'
                    ]
                    
                    for selector in close_selectors:
                        try:
                            close_button = frame.locator(selector)
                            count = await close_button.count()
                            
                            if count > 0:                             
                                
                                is_visible = await close_button.is_visible()
                                is_enabled = await close_button.is_enabled()
                                
                                if is_visible and is_enabled:
                                    # Usar click humano personalizado
                                    await close_button.scroll_into_view_if_needed()
                                    await self._simulate_human_delay(300, 600)
                                    await close_button.hover()
                                    await self._simulate_human_delay(100, 300)
                                    await close_button.click(force=True)
                                    await self._simulate_human_delay(1000, 2000)                                   
                                   
                                    return True
                                    
                        except Exception as selector_error:
                            logger.debug(f"Selector {selector} en frame {i}: {selector_error}")
                            continue
                
                except Exception as frame_error:
                    logger.debug(f"Error en frame {i}: {frame_error}")
                    continue            
            # Si no se encuentra en iframe, intentar cerrar en página principal
            logger.info("⚠️ No se encontró botón cerrar en iframe, intentando en página principal...")
            
            close_selectors_main = [
                'input[name="btnCerrar"]',
                'button[onclick*="cerrar"]',
                'input[value="cerrar"]'
            ]
            
            for selector in close_selectors_main:
                try:
                    element = self.page.locator(selector).first
                    if await element.count() > 0 and await element.is_visible():
                        await self._human_like_click(element)
                        logger.info(f"✅ Diálogo cerrado en página principal con {selector}")
                        return True
                except:
                    continue
            
            # Fallback: presionar Escape
            await self.page.keyboard.press('Escape')
            await self._simulate_human_delay(500, 1000)
            logger.info("✅ Diálogo cerrado con Escape")
            return True
            
        except Exception as e:
            logger.warning(f"Error cerrando diálogo en iframe: {str(e)}")
            return True  # No es crítico si no se puede cerrar

    async def _close_dialog(self) -> bool:
        """Cerrar el diálogo de descarga"""
        try:
            logger.info("🔒 Cerrando diálogo...")
            await self._simulate_human_delay()
            
            close_selectors = [
                'input[name="btnCerrar"]',
                'button[onclick*="cerrar"]',
                'input[value="cerrar"]'
            ]
            
            for selector in close_selectors:
                try:
                    element = self.page.locator(selector).first
                    if await element.count() > 0 and await element.is_visible():
                        await self._human_like_click(element)
                        logger.info(f"✅ Diálogo cerrado con {selector}")
                        return True
                except:
                    continue
            
            # Fallback: presionar Escape
            await self.page.keyboard.press('Escape')
            await self._simulate_human_delay(500, 1000)
            logger.info("✅ Diálogo cerrado con Escape")
            return True
            
        except Exception as e:
            logger.error(f"Error cerrando diálogo: {str(e)}")
            return False

    async def _simulate_human_delay(self, min_ms: int = 500, max_ms: int = 1500):
        """Simular delay humano variable"""
        import random
        delay = random.randint(min_ms, max_ms)
        await self.page.wait_for_timeout(delay)

    async def _human_like_click(self, element) -> bool:
        """Click humano simplificado"""
        try:
            await element.scroll_into_view_if_needed()
            await self._simulate_human_delay(300, 800)
            await element.hover()
            await self._simulate_human_delay(100, 300)
            await element.click()
            await self._simulate_human_delay(100, 300)
            return True
        except Exception as e:
            logger.error(f"Error en click humano: {str(e)}")
            return False