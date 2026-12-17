import asyncio
import os
from pathlib import Path
from datetime import datetime, timedelta
import random
from typing import List, Dict, Optional
from playwright.async_api import Page, Download

from Config import Config
from LoggerHandler import setup_logger

logger = setup_logger(__name__)

class FacturaHandler:
    """Handler para gestionar la descarga de facturas"""
    
    def __init__(self, page: Page):
        self.page = page
        self.download_path = Path(Config.DOWNLOAD_PATH)
        self.download_path.mkdir(parents=True, exist_ok=True)
    
    async def navigate_to_facturas(self) -> bool:
        """Navegar al listado de facturas recibidas"""
        try:
            logger.info("Navegando al listado de facturas...")
            
            # Usar exactamente el selector del test de Playwright
            await self.page.get_by_role('link', name='Listado de facturas recibidas').click()
            
            # Esperar que cargue la página de facturas
            await self.page.wait_for_load_state('networkidle')
            await self.page.wait_for_timeout(10000)
            
            # Verificar que llegamos a la página correcta buscando elementos específicos
            page_loaded = False
            verification_selectors = [
                '#RS_FACTDATE_Begin',  # Campo de fecha inicio del test
                '#RS_FACTDATE_End',    # Campo de fecha fin
                '#setLinks',           # Dropdown de acciones
                'table tbody tr',      # Tabla de facturas
            ]
            
            for selector in verification_selectors:
                try:
                    if await self.page.locator(selector).is_visible(timeout=5000):
                        logger.info(f"✅ Elemento verificado: {selector}")
                        page_loaded = True
                        break
                except:
                    continue
            
            if page_loaded:               
                return True
            else:
                logger.error("❌ No se llegó a la página correcta de facturas")
                # Debug info
                current_url = self.page.url
                page_title = await self.page.title()
                logger.error(f"URL actual: {current_url}")
                logger.error(f"Título: {page_title}")
                return False
                
        except Exception as e:
            logger.error(f"Error navegando a facturas: {str(e)}")
            return False
        
    async def search_facturas(self):
        """Hacer clic en el botón buscar después de configurar fechas"""
        try:
            logger.info("Haciendo clic en botón 'buscar'...")
            
            # Buscar y hacer clic en el botón buscar
            search_button = self.page.get_by_role('button', name='buscar')
            await search_button.wait_for(state="visible", timeout=10000)
            await search_button.click()
            
            # Esperar a que se carguen los resultados
            await self.page.wait_for_load_state('networkidle')
            await self.page.wait_for_timeout(3000)
            
            logger.info("Búsqueda de facturas completada")
            return True
            
        except Exception as e:
            logger.error(f"Error haciendo búsqueda de facturas: {str(e)}")
            return False
    
    async def set_date_filter(self, fecha_inicio: str, fecha_fin: str):
        """Configurar filtro de fechas usando formatos del Config"""
        try:
            
            
            # Convertir fechas usando los formatos del Config
            fecha_inicio_obj = datetime.strptime(fecha_inicio, Config.DATE_API_FORMAT)
            fecha_fin_obj = datetime.strptime(fecha_fin, Config.DATE_API_FORMAT)
            
            # Formatear para el sistema usando el formato del Config
            fecha_inicio_formatted = fecha_inicio_obj.strftime(Config.DATE_INPUT_FORMAT)
            fecha_fin_formatted = fecha_fin_obj.strftime(Config.DATE_INPUT_FORMAT)
            
          
            
            # 1. Desmarcar el checkbox RS_FACTDATE
            await self.page.locator('#RS_FACTDATE').uncheck()
            await self.page.wait_for_timeout(500)
            
            # 2. Marcar el checkbox RS_FACT_IN_DATE
            await self.page.locator('#RS_FACT_IN_DATE').check()
            await self.page.wait_for_timeout(1000)
            
            
            fecha_inicio_input = self.page.locator(Config.FECHA_INICIO_INPUT)
            await fecha_inicio_input.wait_for(state="visible", timeout=10000)
            await fecha_inicio_input.clear()
            await fecha_inicio_input.fill(fecha_inicio_formatted)
            await self.page.wait_for_timeout(500)
            
           
            fecha_fin_input = self.page.locator(Config.FECHA_FIN_INPUT)
            await fecha_fin_input.wait_for(state="visible", timeout=10000)
            await fecha_fin_input.clear()
            await fecha_fin_input.fill(fecha_fin_formatted)
            await self.page.wait_for_timeout(500)
            
            # 5. Hacer clic fuera de los campos para confirmar los cambios
            await self.page.click('body')
            await self.page.wait_for_timeout(1000)
            
          
            
        except Exception as e:
            logger.error(f"Error configurando filtro de fechas: {str(e)}")
            raise

    async def set_nit_emisor_filter(self, nit_emisor: str = None) -> bool:
        """Configurar filtro por NIT del emisor (opcional).

        Si nit_emisor es None/vacío se usa Config.NIT_EMISOR. Si tampoco está
        configurado, no se toca el filtro y se retorna True.
        """
        nit = (str(nit_emisor).strip() if nit_emisor else None) or Config.get_nit_emisor()
        if not nit:
            logger.info("Filtro NIT emisor no configurado, se omite")
            return True

        try:
            logger.info(f"Aplicando filtro NIT emisor: {nit}")

            checkbox = self.page.locator(Config.NIT_EMISOR_CHECKBOX)
            await checkbox.wait_for(state="visible", timeout=10000)
            await checkbox.check()
            await self.page.wait_for_timeout(500)

            nit_input = self.page.locator(Config.NIT_EMISOR_INPUT)
            await nit_input.wait_for(state="visible", timeout=10000)
            await nit_input.click()
            await nit_input.fill(nit)
            await self.page.wait_for_timeout(500)

            await self.page.click('body')
            await self.page.wait_for_timeout(1000)
            return True

        except Exception as e:
            logger.error(f"Error configurando filtro NIT emisor: {str(e)}")
            raise

    async def set_documento_filter(self, numero: str, nit: str = None):
        """Filtro para búsqueda masiva: sin fechas, por número de documento y NIT emisor."""
        # 1. Fechas vacías: desmarcar los filtros de fecha
        for selector in (Config.FECHA_CHECKBOX, Config.FECHA_IN_CHECKBOX):
            checkbox = self.page.locator(selector)
            if await checkbox.count() > 0 and await checkbox.is_checked():
                await checkbox.uncheck()
                await self.page.wait_for_timeout(300)

        # 2. Número de documento
        await self.page.locator(Config.NUM_DOCUMENTO_CHECKBOX).check()
        doc_input = self.page.locator(Config.NUM_DOCUMENTO_INPUT)
        await doc_input.wait_for(state="visible", timeout=10000)
        await doc_input.click()
        await doc_input.fill(numero)
        await self.page.wait_for_timeout(300)

        # 3. NIT emisor (si hay)
        nit = (str(nit).strip() if nit else None) or Config.get_nit_emisor()
        nit_checkbox = self.page.locator(Config.NIT_EMISOR_CHECKBOX)
        if nit:
            await nit_checkbox.check()
            nit_input = self.page.locator(Config.NIT_EMISOR_INPUT)
            await nit_input.wait_for(state="visible", timeout=10000)
            await nit_input.click()
            await nit_input.fill(nit)
        elif await nit_checkbox.is_checked():
            await nit_checkbox.uncheck()
        await self.page.wait_for_timeout(300)

    async def _navigate_to_date(self, target_date, is_start_date: bool = True):
        """Navegar al mes y año correcto en el calendario"""
        try:
            # Obtener fecha actual del calendario
            current_year = datetime.now().year
            current_month = datetime.now().month
            
            target_year = target_date.year
            target_month = target_date.month
            
            # Si es el mismo mes y año, no necesita navegación
            if current_year == target_year and current_month == target_month:
                return
            
            # Determinar dirección de navegación
            months_diff = (target_year - current_year) * 12 + (target_month - current_month)
            
            if months_diff > 0:
                # Navegar hacia adelante
                for _ in range(abs(months_diff)):
                    await self._click_calendar_next()
            elif months_diff < 0:
                # Navegar hacia atrás
                for _ in range(abs(months_diff)):
                    await self._click_calendar_prev()
                    
        except Exception as e:
            logger.warning(f"Error navegando calendario: {str(e)}")
        

    async def _click_calendar_next(self):
        """Hacer clic en siguiente mes del calendario"""
        try:
            # Buscar el botón de siguiente mes (pueden ser diferentes selectores)
            next_selectors = [
                '.calendar-next',
                '.next-month',
                'button[title="Next Month"]',
                '.ui-datepicker-next',
                '[data-handler="next"]'
            ]
            
            for selector in next_selectors:
                try:
                    element = await self.page.query_selector(selector)
                    if element and await element.is_visible():
                        await element.click()
                        await self.page.wait_for_timeout(300)
                        return
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Error haciendo clic en siguiente mes: {str(e)}")

    async def _click_calendar_prev(self):
        """Hacer clic en mes anterior del calendario"""
        try:
            # Buscar el botón de mes anterior
            prev_selectors = [
                '.calendar-prev',
                '.prev-month', 
                'button[title="Previous Month"]',
                '.ui-datepicker-prev',
                '[data-handler="prev"]'
            ]
            
            for selector in prev_selectors:
                try:
                    element = await self.page.query_selector(selector)
                    if element and await element.is_visible():
                        await element.click()
                        await self.page.wait_for_timeout(300)
                        return
                except:
                    continue
                    
        except Exception as e:
            logger.debug(f"Error haciendo clic en mes anterior: {str(e)}")


    async def get_facturas_list(self) -> List[Dict]:
        """Obtener lista de facturas disponibles para descarga"""
        try:
            logger.info("Obteniendo lista de facturas...")
            
            # Esperar que cargue la tabla de facturas
            await self.page.wait_for_selector('table, .grid, .facturas-list', timeout=10000)
            await self.page.wait_for_timeout(2000)
            
            # Intentar encontrar filas de facturas
            facturas = []
            
            # Varios selectores posibles para las filas de facturas
            row_selectors = [
                'table tbody tr',
                '.grid-row',
                '.factura-row',
                'tr:has(td)',
            ]
            
            rows = None
            for selector in row_selectors:
                try:
                    rows = await self.page.locator(selector).all()
                    if rows:
                        break
                except:
                    continue
            
            if not rows:
                logger.warning("No se encontraron filas de facturas")
                return []
            
            logger.info(f"Encontradas {len(rows)} filas potenciales")
            
            # Procesar cada fila
            for i, row in enumerate(rows):
                try:
                    # Obtener texto de la fila para extraer información
                    row_text = await row.text_content()
                    
                    if not row_text or len(row_text.strip()) < 10:
                        continue
                    
                    # Buscar checkbox o elemento seleccionable
                    checkbox = row.locator('input[type="checkbox"]').first
                    
                    if await checkbox.is_visible():
                        factura_info = {
                            'numero': f'factura_{i+1}',  # Placeholder
                            'row_index': i,
                            'checkbox': checkbox,
                            'row_element': row,
                            'texto': row_text[:100]  # Primeros 100 caracteres
                        }
                        facturas.append(factura_info)
                        
                except Exception as e:
                    logger.debug(f"Error procesando fila {i}: {str(e)}")
                    continue
            
            logger.info(f"✅ Se encontraron {len(facturas)} facturas procesables")
            return facturas
            
        except Exception as e:
            logger.error(f"Error obteniendo lista de facturas: {str(e)}")
            return []
    
    async def select_all_facturas(self) -> bool:
        """Seleccionar todas las facturas disponibles"""
        try:
            logger.info("Seleccionando todas las facturas...")
            
            # Buscar enlace "Seleccionar todo"
            select_all_selectors = [
                'a:has-text("Seleccionar todo")',
                'link:has-text("Seleccionar todo")',
                '.select-all',
                '#selectAll'
            ]
            
            for selector in select_all_selectors:
                try:
                    element = self.page.locator(selector)
                    if await element.is_visible():
                        await element.click()
                        await self.page.wait_for_timeout(1000)
                        logger.info("✅ 'Seleccionar todo' clickeado")
                        return True
                except:
                    continue
            
            # Fallback: usar getByRole
            try:
                await self.page.get_by_role('link', name='Seleccionar todo', exact=True).click()
                await self.page.wait_for_timeout(1000)
                return True
            except:
                logger.error("No se pudo encontrar 'Seleccionar todo'")
                return False
                
        except Exception as e:
            logger.error(f"Error seleccionando todas las facturas: {str(e)}")
            return False
    
    async def download_selected_facturas(self) -> bool:
        """Descargar las facturas seleccionadas siguiendo exactamente el test"""
        try:
            logger.info("Iniciando descarga de facturas seleccionadas...")
            
            # Paso 1: Seleccionar opción en dropdown (exacto del test)
            logger.info("Seleccionando opción de descarga...")
            await self.page.locator('#setLinks').select_option('Descargar documento tributarios seleccionados')
            await self.page.wait_for_timeout(1000)
            
            # Paso 2: Hacer clic en validar (exacto del test)
            logger.info("Validando selección...")
            await self.page.locator('input[name="validSetLinks"]').click()
            await self.page.wait_for_timeout(3000)  # Esperar más tiempo para el iframe
            
            # Paso 3: Esperar y manejar iframe (exacto del test)
            logger.info("Esperando iframe de descarga...")
            iframe_selector = 'iframe[name="IdialogoListFacts"]'
            
            try:
                await self.page.wait_for_selector(iframe_selector, timeout=15000)
                
                # Obtener el frame del iframe
                iframe_element = await self.page.locator(iframe_selector)
                iframe = await iframe_element.content_frame()
                
                if not iframe:
                    logger.error("❌ No se pudo acceder al contenido del iframe")
                    return False
                
                logger.info("✅ Iframe encontrado, buscando botón de descarga...")
                
                # Paso 4: Configurar listener para capturar descarga antes de hacer clic
                download_promise = self.page.wait_for_download(timeout=60000)  # 60 segundos
                
                # Hacer clic en el botón de descargar dentro del iframe (exacto del test)
                download_button = iframe.get_by_role('button', name='descargar')
                await download_button.click()
                
                logger.info("🔽 Esperando descarga...")
                
                # Esperar la descarga
                download = await download_promise
                
                # Guardar el archivo descargado con timestamp
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                filename = f"facturas_{timestamp}.zip"
                download_path = self.download_path / filename
                
                await download.save_as(download_path)
                
                # Verificar que el archivo se descargó correctamente
                if download_path.exists() and download_path.stat().st_size > 0:
                    size_mb = download_path.stat().st_size / (1024 * 1024)
                    logger.info(f"✅ Descarga completada exitosamente: {filename} ({size_mb:.1f} MB)")
                    return True
                else:
                    logger.error("❌ El archivo descargado está vacío o no existe")
                    return False
                
            except TimeoutError:
                logger.error("❌ Timeout esperando iframe o descarga")
                return False
                
        except Exception as e:
            logger.error(f"Error en descarga: {str(e)}")
            return False
    
    async def download_facturas_process(self) -> Dict:
        """Proceso completo de descarga de facturas siguiendo exactamente el test de Playwright"""
        try:
            logger.info("Iniciando proceso de descarga completo...")
            
            # Paso 1: Seleccionar todas las facturas (exacto del test)
            logger.info("Seleccionando todas las facturas...")
            await self.page.get_by_role('link', name='Seleccionar todo', exact=True).click()
            await self.page.wait_for_timeout(1000)
            
            # Verificar que se seleccionaron
            selected_checkboxes = await self.page.locator('input[type="checkbox"]:checked').count()
            logger.info(f"📋 Facturas seleccionadas: {selected_checkboxes}")
            
            if selected_checkboxes == 0:
                return {
                    "success": False,
                    "error": "No se seleccionaron facturas para descargar"
                }
            
            # Paso 2: Ejecutar descarga
            if await self.download_selected_facturas():
                return {
                    "success": True,
                    "total_facturas": selected_checkboxes,
                    "downloaded": selected_checkboxes,
                    "download_path": str(self.download_path),
                    "message": "Descarga completada exitosamente"
                }
            else:
                return {
                    "success": False,
                    "error": "Error en el proceso de descarga"
                }
                
        except Exception as e:
            logger.error(f"Error en proceso de descarga: {str(e)}")
            return {
                "success": False,
                "error": f"Error inesperado: {str(e)}"
            }
    
    async def download_factura(self, factura_info: Dict) -> bool:
        """Descargar una factura individual (método legacy para compatibilidad)"""
        logger.info(f"Descarga individual no implementada para {factura_info.get('numero', 'N/A')}")
        return False
    
    async def navigate_to_page(self, target_page: int) -> bool:
        """
        Navegar directamente a la página específica modificando irPagina()
        No depende de que el enlace esté visible, siempre modifica dinámicamente
        """
        try:
            # Si la página objetivo es 1, continuar sin navegar
            if target_page == 1:
                logger.info("Página objetivo es 1, continuando sin navegar")
                return True
            
            logger.info(f"➡️ Navegando directamente a página {target_page}...")
            
            # Verificar que existen enlaces de paginación
            pagination_links = self.page.locator('a[onclick*="irPagina"]')
            link_count = await pagination_links.count()
            
            if link_count == 0:
                logger.error("No se encontraron enlaces de paginación")
                return False
            
            logger.info(f"Encontrados {link_count} enlaces de paginación")
            
            # Intentar navegar modificando SIEMPRE el onclick (no verificar visibilidad)
            for attempt in range(Config.MAX_ERROR_RETRIES):
                try:
                    logger.info(f"Intento {attempt + 1}/{Config.MAX_ERROR_RETRIES} - Modificando irPagina a página {target_page}")
                    
                    # ESTRATEGIA PRINCIPAL: Modificar dinámicamente CUALQUIER enlace de paginación
                    success = await self.page.evaluate(f'''
                        (targetPage) => {{
                            console.log('Buscando enlaces irPagina...');
                            const links = document.querySelectorAll('a[onclick*="irPagina"]');
                            console.log('Enlaces encontrados:', links.length);
                            
                            if (links.length > 0) {{
                                // Tomar el primer enlace disponible (sin importar si está visible)
                                const linkToModify = links[0];
                                console.log('Enlace original onclick:', linkToModify.getAttribute('onclick'));
                                
                                // Modificar el onclick para ir a la página objetivo
                                linkToModify.setAttribute('onclick', `irPagina(${{targetPage}})`);
                                
                                // Opcional: cambiar el texto visual también
                                linkToModify.textContent = targetPage.toString();
                                
                                console.log('Enlace modificado onclick:', linkToModify.getAttribute('onclick'));
                                console.log('Haciendo clic en enlace modificado...');
                                
                                // Hacer clic en el enlace modificado
                                linkToModify.click();
                                return true;
                            }}
                            
                            console.log('No se encontraron enlaces para modificar');
                            return false;
                        }}
                    ''', target_page)
                    
                    if not success:
                        logger.error("No se pudo modificar ningún enlace de paginación")
                        
                        # ESTRATEGIA ALTERNATIVA: Ejecutar irPagina directamente si existe la función
                        try:
                            await self.page.evaluate(f'irPagina({target_page})')
                            logger.info("✅ Función irPagina ejecutada directamente")
                            success = True
                        except Exception as e:
                            logger.warning(f"No se pudo ejecutar irPagina directamente: {str(e)}")
                            continue
                    else:
                        logger.info("✅ Enlace modificado y clickeado exitosamente")
                    
                    if success:
                        # Esperar a que la página cargue
                        logger.info("⏳ Esperando carga de página...")
                        await self.page.wait_for_timeout(2000)
                        await self.page.wait_for_load_state('networkidle', timeout=20000)
                        await self.page.wait_for_timeout(random.randint(1000, 2000))
                        
                        # Verificar que llegamos a la página correcta
                        current_page_info = await self.page.evaluate('''
                            () => {
                                // Buscar indicador de página actual en diferentes formas
                                let pageInfo = '';
                                
                                // Buscar texto "Página X"
                                const pageElements = document.querySelectorAll('*');
                                for (let element of pageElements) {
                                    const text = element.textContent;
                                    if (text && text.includes('Página')) {
                                        pageInfo += text + ' ';
                                    }
                                }
                                
                                // Buscar enlaces de paginación actuales para confirmar
                                const currentLinks = document.querySelectorAll('a[onclick*="irPagina"]');
                                const currentPages = [];
                                currentLinks.forEach(link => {
                                    const onclick = link.getAttribute('onclick');
                                    const match = onclick.match(/irPagina\\((\\d+)\\)/);
                                    if (match) {
                                        currentPages.push(parseInt(match[1]));
                                    }
                                });
                                
                                return {
                                    pageInfoText: pageInfo.trim(),
                                    availablePages: currentPages,
                                    url: window.location.href
                                };
                            }
                        ''')
                        
                        logger.info(f"✅ Navegación completada a página {target_page}")
                        logger.info(f"Páginas ahora disponibles: {current_page_info['availablePages']}")
                        if current_page_info['pageInfoText']:
                            logger.info(f"Info de página: {current_page_info['pageInfoText']}")
                        
                        return True
                    
                except Exception as e:
                    logger.warning(f"Error en intento {attempt + 1}: {str(e)}")
                    
                    if attempt < Config.MAX_ERROR_RETRIES - 1:
                        await self.page.wait_for_timeout(2000)
                    else:
                        logger.error(f"❌ Fallaron todos los intentos para navegar a página {target_page}")
                        return False
            
            return False
        
        except Exception as e:
            logger.error(f"Error navegando a página {target_page}: {str(e)}")
            return False

    async def navigate_pagination_by_two(self, start_page: int = None, max_pages: int = None) -> Dict:
        """
        Navegar por las páginas de dos en dos para procesar facturas
        
        Args:
            start_page (int): Página inicial (usa Config.START_PAGE si no se especifica)
            max_pages (int): Número máximo de páginas a procesar (opcional)
            
        Returns:
            Dict: Resultado del procesamiento de páginas
        """
        try:
            # Usar Config.START_PAGE si no se especifica start_page
            current_page = start_page if start_page is not None else Config.START_PAGE
            processed_pages = 0
            total_facturas_downloaded = 0
            successful_pages = []
            failed_pages = []
            
            logger.info(f"🚀 Iniciando navegación de dos en dos desde página {current_page}")
            
            while True:
                # Verificar límite máximo de páginas
                if max_pages and processed_pages >= max_pages:
                    logger.info(f"Alcanzado límite máximo de páginas: {max_pages}")
                    break
                
                logger.info(f"📄 Procesando página {current_page} ({processed_pages + 1})")
                
                # Navegar a la página actual
                if await self.navigate_to_page(current_page):
                    try:
                        # Procesar las facturas de esta página
                        result = await self.download_facturas_process()
                        
                        if result.get("success"):
                            successful_pages.append(current_page)
                            total_facturas_downloaded += result.get("total_facturas", 0)
                            logger.info(f"✅ Página {current_page} procesada exitosamente")
                        else:
                            failed_pages.append(current_page)
                            logger.error(f"❌ Error procesando página {current_page}: {result.get('error', 'Error desconocido')}")
                            
                    except Exception as e:
                        failed_pages.append(current_page)
                        logger.error(f"❌ Excepción procesando página {current_page}: {str(e)}")
                else:
                    logger.error(f"❌ No se pudo navegar a página {current_page}")
                    failed_pages.append(current_page)
                
                # Incrementar de dos en dos
                current_page += 2
                processed_pages += 1
                
                # Pausa entre páginas
                await self.page.wait_for_timeout(random.randint(1000, 3000))
            
            # Resumen del procesamiento
            summary = {
                "success": len(successful_pages) > 0,
                "total_pages_processed": processed_pages,
                "successful_pages": successful_pages,
                "failed_pages": failed_pages,
                "total_facturas_downloaded": total_facturas_downloaded,
                "message": f"Procesadas {processed_pages} páginas. Exitosas: {len(successful_pages)}, Fallidas: {len(failed_pages)}"
            }
            
            logger.info(f"📊 Resumen: {summary['message']}")
            return summary
            
        except Exception as e:
            logger.error(f"Error en navegación por páginas: {str(e)}")
            return {
                "success": False,
                "error": f"Error inesperado: {str(e)}",
                "total_pages_processed": processed_pages,
                "successful_pages": successful_pages,
                "failed_pages": failed_pages
            }
    
    async def get_pagination_info(self) -> Dict:
        """
        Obtener información sobre la paginación disponible
        
        Returns:
            Dict: Información de paginación (páginas disponibles, total, etc.)
        """
        try:
            page_info = await self.page.evaluate('''
                () => {
                    const links = document.querySelectorAll('a[onclick*="irPagina"]');
                    const pageNumbers = [];
                    
                    links.forEach(link => {
                        const onclick = link.getAttribute('onclick');
                        const match = onclick.match(/irPagina\\((\\d+)\\)/);
                        if (match) {
                            pageNumbers.push(parseInt(match[1]));
                        }
                    });
                    
                    // También buscar indicadores de total de páginas
                    const pageIndicators = document.querySelectorAll('*');
                    let totalPagesText = null;
                    
                    for (let element of pageIndicators) {
                        const text = element.textContent;
                        if (text && (text.includes('de') || text.includes('total') || text.includes('páginas'))) {
                            totalPagesText = text;
                            break;
                        }
                    }
                    
                    return {
                        availablePages: pageNumbers.sort((a, b) => a - b),
                        totalLinks: links.length,
                        maxPage: pageNumbers.length > 0 ? Math.max(...pageNumbers) : 0,
                        minPage: pageNumbers.length > 0 ? Math.min(...pageNumbers) : 0,
                        totalPagesText: totalPagesText
                    };
                }
            ''')
            
            return page_info
            
        except Exception as e:
            logger.error(f"Error obteniendo información de paginación: {str(e)}")
            return {
                "availablePages": [],
                "totalLinks": 0,
                "maxPage": 0,
                "minPage": 0,
                "error": str(e)
            }

    async def process_all_facturas_paginated(self, fecha_inicio: str, fecha_fin: str, start_page: int = None, max_pages: int = None) -> Dict:
        """
        Proceso completo de descarga con paginación de dos en dos
        
        Args:
            fecha_inicio (str): Fecha de inicio en formato Config.DATE_API_FORMAT
            fecha_fin (str): Fecha de fin en formato Config.DATE_API_FORMAT
            start_page (int): Página inicial (opcional, usa Config.START_PAGE por defecto)
            max_pages (int): Número máximo de páginas a procesar (opcional)
            
        Returns:
            Dict: Resultado completo del procesamiento
        """
        try:
            logger.info("🚀 Iniciando proceso completo de descarga paginada")
            
            # Paso 1: Navegar al listado de facturas
            if not await self.navigate_to_facturas():
                return {
                    "success": False,
                    "error": "No se pudo navegar al listado de facturas"
                }
            
            # Paso 2: Configurar filtros de fecha
            logger.info("⚙️ Configurando filtros de fecha...")
            await self.set_date_filter(fecha_inicio, fecha_fin)
            await self.set_nit_emisor_filter()
            
            # Paso 3: Ejecutar búsqueda
            if not await self.search_facturas():
                return {
                    "success": False,
                    "error": "Error ejecutando búsqueda de facturas"
                }
            
            # Paso 4: Obtener información de paginación
            pagination_info = await self.get_pagination_info()
            logger.info(f"📊 Info paginación: {pagination_info}")
            
            if pagination_info.get("totalLinks", 0) == 0:
                logger.warning("No se encontró paginación, procesando página actual únicamente")
                result = await self.download_facturas_process()
                return {
                    "success": result.get("success", False),
                    "total_pages_processed": 1,
                    "successful_pages": [1] if result.get("success") else [],
                    "failed_pages": [] if result.get("success") else [1],
                    "total_facturas_downloaded": result.get("total_facturas", 0),
                    "pagination_info": pagination_info,
                    "message": "Procesada página única sin paginación"
                }
            
            # Paso 5: Procesar páginas de dos en dos
            logger.info("📄 Iniciando procesamiento paginado...")
            result = await self.navigate_pagination_by_two(start_page, max_pages)
            
            # Añadir información de paginación al resultado
            result["pagination_info"] = pagination_info
            result["date_range"] = {
                "fecha_inicio": fecha_inicio,
                "fecha_fin": fecha_fin
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Error en proceso completo paginado: {str(e)}")
            return {
                "success": False,
                "error": f"Error inesperado: {str(e)}",
                "total_pages_processed": 0,
                "successful_pages": [],
                "failed_pages": []
            }

    async def navigate_to_specific_pages(self, page_numbers: List[int]) -> Dict:
        """
        Navegar a páginas específicas proporcionadas en una lista
        
        Args:
            page_numbers (List[int]): Lista de números de página a procesar
            
        Returns:
            Dict: Resultado del procesamiento de páginas específicas
        """
        try:
            logger.info(f"🎯 Navegando a páginas específicas: {page_numbers}")
            
            processed_pages = 0
            total_facturas_downloaded = 0
            successful_pages = []
            failed_pages = []
            
            for page_num in page_numbers:
                try:
                    logger.info(f"📄 Procesando página específica: {page_num} ({processed_pages + 1}/{len(page_numbers)})")
                    
                    if await self.navigate_to_page(page_num):
                        try:
                            # Procesar las facturas de esta página
                            result = await self.download_facturas_process()
                            
                            if result.get("success"):
                                successful_pages.append(page_num)
                                total_facturas_downloaded += result.get("total_facturas", 0)
                                logger.info(f"✅ Página {page_num} procesada exitosamente")
                            else:
                                failed_pages.append(page_num)
                                logger.error(f"❌ Error procesando página {page_num}: {result.get('error', 'Error desconocido')}")
                                
                        except Exception as e:
                            failed_pages.append(page_num)
                            logger.error(f"❌ Excepción procesando página {page_num}: {str(e)}")
                    else:
                        failed_pages.append(page_num)
                        logger.error(f"❌ No se pudo navegar a página {page_num}")
                    
                    processed_pages += 1
                    
                    # Pausa entre páginas
                    if processed_pages < len(page_numbers):  # No pausar después de la última página
                        await self.page.wait_for_timeout(random.randint(1000, 3000))
                        
                except Exception as e:
                    failed_pages.append(page_num)
                    logger.error(f"❌ Error procesando página {page_num}: {str(e)}")
                    processed_pages += 1
                    continue
            
            # Resumen del procesamiento
            summary = {
                "success": len(successful_pages) > 0,
                "total_pages_processed": processed_pages,
                "successful_pages": successful_pages,
                "failed_pages": failed_pages,
                "total_facturas_downloaded": total_facturas_downloaded,
                "requested_pages": page_numbers,
                "message": f"Procesadas {processed_pages}/{len(page_numbers)} páginas específicas. Exitosas: {len(successful_pages)}, Fallidas: {len(failed_pages)}"
            }
            
            logger.info(f"📊 Resumen páginas específicas: {summary['message']}")
            return summary
            
        except Exception as e:
            logger.error(f"Error navegando a páginas específicas: {str(e)}")
            return {
                "success": False,
                "error": f"Error inesperado: {str(e)}",
                "total_pages_processed": processed_pages,
                "successful_pages": successful_pages,
                "failed_pages": failed_pages,
                "requested_pages": page_numbers
            }

    async def close_any_modal_or_iframe(self) -> bool:
        """
        Cerrar cualquier modal o iframe que pueda estar abierto
        Útil para limpiar el estado antes de navegar a otra página
        """
        try:
            logger.info("🧹 Cerrando modales o iframes abiertos...")
            
            # Buscar botones de cerrar comunes
            close_selectors = [
                'button[title="Cerrar"]',
                'button[title="Close"]',
                '.close',
                '.modal-close',
                'button:has-text("Cerrar")',
                'button:has-text("Close")',
                '[data-dismiss="modal"]',
                '.ui-dialog-titlebar-close'
            ]
            
            for selector in close_selectors:
                try:
                    element = self.page.locator(selector)
                    if await element.is_visible():
                        await element.click()
                        await self.page.wait_for_timeout(500)
                        logger.info(f"✅ Cerrado elemento con selector: {selector}")
                        return True
                except:
                    continue
            
            # Intentar presionar Escape
            try:
                await self.page.keyboard.press('Escape')
                await self.page.wait_for_timeout(500)
                logger.info("✅ Presionada tecla Escape")
                return True
            except:
                pass
            
            logger.info("ℹ️ No se encontraron modales para cerrar")
            return True
            
        except Exception as e:
            logger.warning(f"Error cerrando modales: {str(e)}")
            return False

    async def verify_page_loaded(self) -> bool:
        """
        Verificar que la página de facturas esté completamente cargada
        
        Returns:
            bool: True si la página está cargada correctamente
        """
        try:
            logger.info("🔍 Verificando que la página esté completamente cargada...")
            
            # Elementos que deberían estar presentes en la página de facturas
            required_elements = [
                '#setLinks',  # Dropdown de acciones
                'table tbody tr, .grid-row',  # Filas de facturas
                'a:has-text("Seleccionar todo")',  # Enlace seleccionar todo
            ]
            
            all_elements_found = True
            for selector in required_elements:
                try:
                    element = self.page.locator(selector).first
                    if not await element.is_visible(timeout=5000):
                        logger.warning(f"❌ Elemento no visible: {selector}")
                        all_elements_found = False
                except:
                    logger.warning(f"❌ Elemento no encontrado: {selector}")
                    all_elements_found = False
            
            if all_elements_found:
                logger.info("✅ Página completamente cargada")
                return True
            else:
                logger.warning("⚠️ La página no está completamente cargada")
                return False
                
        except Exception as e:
            logger.error(f"Error verificando carga de página: {str(e)}")
            return False

    async def get_current_page_stats(self) -> Dict:
        """
        Obtener estadísticas de la página actual (número de facturas, etc.)
        
        Returns:
            Dict: Estadísticas de la página actual
        """
        try:
            logger.info("📊 Obteniendo estadísticas de página actual...")
            
            # Contar filas de facturas
            facturas_rows = await self.page.locator('table tbody tr').count()
            
            # Contar checkboxes
            total_checkboxes = await self.page.locator('input[type="checkbox"]').count()
            
            # Obtener texto informativo de la página
            page_text = await self.page.evaluate('''
                () => {
                    const elements = document.querySelectorAll('*');
                    let infoText = '';
                    
                    for (let element of elements) {
                        const text = element.textContent;
                        if (text && (text.includes('Página') || text.includes('registros') || text.includes('resultados'))) {
                            infoText += text + ' ';
                        }
                    }
                    
                    return infoText.trim();
                }
            ''')
            
            stats = {
                "facturas_rows": facturas_rows,
                "total_checkboxes": total_checkboxes,
                "page_info_text": page_text,
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"📊 Estadísticas: {facturas_rows} filas, {total_checkboxes} checkboxes")
            return stats
            
        except Exception as e:
            logger.error(f"Error obteniendo estadísticas: {str(e)}")
            return {
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }

    async def wait_for_page_ready(self, timeout: int = 30000) -> bool:
        """
        Esperar a que la página esté lista para interactuar
        
        Args:
            timeout (int): Tiempo máximo de espera en milisegundos
            
        Returns:
            bool: True si la página está lista
        """
        try:
            logger.info(f"⏳ Esperando que la página esté lista (timeout: {timeout}ms)...")
            
            # Esperar estados de carga
            await self.page.wait_for_load_state('networkidle', timeout=timeout)
            
            # Esperar elementos críticos
            critical_elements = [
                '#setLinks',
                'table tbody tr',
            ]
            
            for selector in critical_elements:
                try:
                    await self.page.wait_for_selector(selector, timeout=timeout//len(critical_elements))
                    logger.info(f"✅ Elemento crítico cargado: {selector}")
                except:
                    logger.warning(f"⚠️ Elemento crítico no cargó: {selector}")
            
            # Pausa adicional para estabilización
            await self.page.wait_for_timeout(2000)
            
            logger.info("✅ Página lista para interactuar")
            return True
            
        except Exception as e:
            logger.error(f"Error esperando página lista: {str(e)}")
            return False