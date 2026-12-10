import time
from playwright.async_api import Page
from LoggerHandler import setup_logger
from Config import Config

logger = setup_logger(__name__)

class LoginHandler:
    
    def __init__(self, page: Page):
        self.page = page
    
    # async def login(self, username: str, password: str) -> bool:
    #     """Realiza el login en el sitio con anti-detección"""
    #     try:
    #         logger.info("Iniciando proceso de login...")
            
    #         # Solo ir a la página principal con timeout más largo
    #         logger.info("Navegando a página principal...")
    #         await self.page.goto(Config.BASE_URL,wait_until="domcontentloaded",timeout=60000)  # 60 segundos en lugar del default
            
    #         # Esperar más tiempo para que cargue completamente
    #         await self.page.wait_for_timeout(20000)  # 10 segundos adicionales
    #         await self.page.wait_for_load_state('networkidle', timeout=30000)  # 30 segundos para networkidle
            
    #         # Verificar si apareció el mensaje de "Operación no permitida"
    #         try:
    #             error_text = await self.page.text_content()
    #             if "operación no permitida" in error_text.lower() or "operation not permitted" in error_text.lower():
    #                 logger.error("❌ Sitio bloqueó el acceso - Operación no permitida")
    #                 return False
    #         except:
    #             pass
            
    #         # Esperar a que aparezcan los campos de login con timeout más largo
    #         try:
    #             await self.page.wait_for_selector('input[name="usuario"]', timeout=30000)  # 30 segundos
    #         except:
    #             logger.error("❌ No se encontraron campos de login - posible bloqueo")
    #             return False
            
            
            
    #         # Mover mouse a diferentes posiciones
    #         await self.page.mouse.move(100, 100)
    #         await self.page.wait_for_timeout(500)
    #         await self.page.mouse.move(300, 200)
    #         await self.page.wait_for_timeout(500)
            
            
    #         username_field = self.page.locator('input[name="usuario"]')
    #         await username_field.hover()
    #         await self.page.wait_for_timeout(500)
    #         await username_field.click()
    #         await self.page.wait_for_timeout(300)
            
    #         # Limpiar y escribir caracter por caracter (más humano)
    #         await username_field.fill('')
    #         for char in username:
    #             await self.page.keyboard.type(char)
    #             await self.page.wait_for_timeout(50)  # Pausa entre caracteres
            
    #         await self.page.wait_for_timeout(500)
            
           
    #         password_field = self.page.locator('input[name="clave"]')
    #         await password_field.hover()
    #         await self.page.wait_for_timeout(500)
    #         await password_field.click()
    #         await self.page.wait_for_timeout(300)
            
    #         await password_field.fill('')
    #         for char in password:
    #             await self.page.keyboard.type(char)
    #             await self.page.wait_for_timeout(50)
            
    #         # Esperar un momento antes de hacer clic
    #         await self.page.wait_for_timeout(1000)
            
           
    #         enter_button = self.page.get_by_text('Entrar')
    #         await enter_button.hover()
    #         await self.page.wait_for_timeout(500)
    #         await enter_button.click()
            
    #         # Esperar más tiempo para el resultado
    #         await self.page.wait_for_timeout(8000)
    #         await self.page.wait_for_load_state('networkidle')
            
    #         # Usar la verificación robusta existente
    #         return await self._verify_login_success()
            
    #     except Exception as e:
    #         logger.error(f"Error durante el login: {str(e)}")
    #         return False

    async def login(self, username: str, password: str) -> bool:
        """Realiza el login en el sitio con anti-detección"""
        try:
            logger.info("Iniciando proceso de login...")
            await self.page.wait_for_timeout(15000)  # 15 segundos adicionales
            # Solo ir a la página principal con timeout más largo
            logger.info("Navegando a página principal...")
            await self.page.goto(Config.BASE_URL, wait_until="domcontentloaded", timeout=120000)  # 120 segundos
            
            # Esperar más tiempo para que cargue completamente
            await self.page.wait_for_timeout(10000)  # 10 segundos adicionales
            await self.page.wait_for_load_state('networkidle', timeout=60000)  # 60 segundos para networkidle
            
            # Verificar si apareció el mensaje de "Operación no permitida"
            try:
                error_text = await self.page.text_content()
                if "operación no permitida" in error_text.lower() or "operation not permitted" in error_text.lower():
                    logger.error("❌ Sitio bloqueó el acceso - Operación no permitida")
                    return False
            except:
                pass
            
            # Esperar a que aparezcan los campos de login con timeout más largo
            try:
                await self.page.wait_for_selector('input[name="usuario"]', timeout=60000)  # 60 segundos
            except:
                logger.error("❌ No se encontraron campos de login - posible bloqueo")
                return False
            
            # Resto del código continúa igual...
            # Simular comportamiento humano con movimientos de mouse
            logger.info("Simulando comportamiento humano...")
            
            # Mover mouse a diferentes posiciones
            await self.page.mouse.move(100, 100)
            await self.page.wait_for_timeout(500)            
            
            # Llenar usuario con comportamiento humano
            logger.info("Llenando campo de usuario...")
            username_field = self.page.locator('input[name="usuario"]')
            await username_field.hover()            
            await username_field.click()
            
            # Limpiar y escribir caracter por caracter (más humano)
            await username_field.fill('')
            for char in username:
                await self.page.keyboard.type(char)
                await self.page.wait_for_timeout(50)  # Pausa entre caracteres
            
            # Llenar contraseña de forma similar
            logger.info("Llenando campo de contraseña...")
            password_field = self.page.locator('input[name="clave"]')
            await password_field.hover()
            
            await password_field.click()
            
            await password_field.fill('')
            for char in password:
                await self.page.keyboard.type(char)
                await self.page.wait_for_timeout(50)
            
            # Esperar un momento antes de hacer clic
            await self.page.wait_for_timeout(500)
            
            # Hacer clic en el botón "Entrar" con hover primero
            logger.info("Haciendo clic en botón Entrar...")
            enter_button = self.page.get_by_text('Entrar')
            await enter_button.hover()
            await self.page.wait_for_timeout(500)
            await enter_button.click()
            
            # Esperar más tiempo para el resultado
            await self.page.wait_for_timeout(10000)  # 10 segundos
            await self.page.wait_for_load_state('networkidle', timeout=60000)  # 60 segundos
            
            # Usar la verificación robusta existente
            return await self._verify_login_success()
            
        except Exception as e:
            logger.error(f"Error durante el login: {str(e)}")
            return False
    
    async def _verify_login_success(self) -> bool:
        """Verificar si el login fue exitoso con lógica mejorada"""
        try:
         
            
            # Esperar diferentes escenarios posibles después del click
            await self.page.wait_for_timeout(2000)
            
            # MÉTODO 1: Verificar si desaparecieron los campos de login
            try:
                # Si los campos de login ya no están visibles, probablemente fue exitoso
                username_field = await self.page.query_selector('input[name="usuario"]')
                password_field = await self.page.query_selector('input[name="clave"]')
                
                if username_field and password_field:
                    username_visible = await username_field.is_visible()
                    password_visible = await password_field.is_visible()
                    
                    if not username_visible and not password_visible:
                        logger.info("Login exitoso - Campos de login desaparecieron")
                        return True
                        
            except Exception as e:
                logger.debug(f"Error verificando campos de login: {e}")
            
            # MÉTODO 2: Esperar por cambios en la página con múltiples estrategias
            max_attempts = 3
            for attempt in range(max_attempts):
                logger.info(f"Intento de verificación {attempt + 1}/{max_attempts}")
                
                # Esperar un poco más en cada intento
                await self.page.wait_for_timeout(2000 * (attempt + 1))
                
                # Verificar por desaparición del botón "Entrar"
                try:
                    enter_button = self.page.get_by_text('Entrar')
                    if not await enter_button.is_visible():
                        logger.info("Login exitoso - Botón Entrar ya no visible")
                        return True
                except:
                    pass
                
                # Verificar elementos típicos de páginas autenticadas
                success_patterns = [
                    # Textos comunes después del login
                    '*:has-text("Bienvenido")',
                    '*:has-text("Dashboard")',
                    '*:has-text("Inicio")',
                    '*:has-text("Menú")',
                    '*:has-text("Cerrar")',
                    '*:has-text("Salir")',
                    # Enlaces de navegación típicos
                    'a[href*="facturas"]',
                    'a[href*="dashboard"]',
                    'a[href*="inicio"]',
                    'a[href*="logout"]',
                    'a[href*="salir"]',
                    # Elementos de interfaz comunes
                    '.navbar',
                    '.header',
                    '.sidebar',
                    '.menu',
                    'nav'
                ]
                
                for pattern in success_patterns:
                    try:
                        elements = await self.page.query_selector_all(pattern)
                        if len(elements) > 0:
                            # Verificar si al menos uno es visible
                            for element in elements:
                                if await element.is_visible():
                                    text_content = await element.text_content()
                                    logger.info(f"Login exitoso - Elemento encontrado: {pattern} (texto: {text_content[:50]})")
                                    return True
                    except:
                        continue
            
            # MÉTODO 3: Verificar errores explícitos
            await self.page.wait_for_timeout(1000)
            
            error_patterns = [
                '*:has-text("incorrecto")',
                '*:has-text("inválido")',
                '*:has-text("error")',
                '*:has-text("fallido")',
                '.error',
                '.alert',
                '.message'
            ]
            
            for pattern in error_patterns:
                try:
                    elements = await self.page.query_selector_all(pattern)
                    for element in elements:
                        if await element.is_visible():
                            error_text = await element.text_content()
                            if any(word in error_text.lower() for word in ['error', 'incorrecto', 'inválido', 'fallido']):
                                logger.error(f"Error de login detectado: {error_text}")
                                return False
                except:
                    continue
            
            # MÉTODO 4: Verificar por ausencia de formulario de login
            try:
                # Si ya no hay formulario de login visible, asumimos éxito
                login_forms = await self.page.query_selector_all('form')
                login_form_visible = False
                
                for form in login_forms:
                    if await form.is_visible():
                        form_html = await form.inner_html()
                        if 'usuario' in form_html.lower() and 'clave' in form_html.lower():
                            login_form_visible = True
                            break
                
                if not login_form_visible:
                    logger.info("Login exitoso - Formulario de login ya no visible")
                    return True
                    
            except Exception as e:
                logger.debug(f"Error verificando formulario: {e}")
            
            # MÉTODO 5: Análisis del DOM completo
            try:
                # Obtener todo el contenido visible de la página
                body_text = await self.page.locator('body').text_content()
                
                # Palabras que indican login exitoso
                success_words = ['bienvenido', 'dashboard', 'facturas', 'menú', 'inicio', 'cerrar sesión']
                # Palabras que indican login fallido  
                error_words = ['usuario', 'contraseña', 'entrar', 'login', 'iniciar sesión']
                
                success_count = sum(1 for word in success_words if word in body_text.lower())
                error_count = sum(1 for word in error_words if word in body_text.lower())
                
                logger.info(f"Análisis de contenido - Éxito: {success_count}, Error: {error_count}")
                
                # Si hay más indicadores de éxito que de error, probablemente funcionó
                if success_count > error_count:
                    logger.info("Login exitoso - Análisis de contenido positivo")
                    return True
                    
            except Exception as e:
                logger.debug(f"Error en análisis de contenido: {e}")
            
            # Si llegamos aquí, no pudimos determinar el estado
            logger.warning("No se pudo determinar el estado del login definitivamente")
            
            # Tomar una captura de pantalla para debug
            try:
                await self.page.screenshot(path=f"login_debug_{int(time.time())}.png")
                logger.info("Captura de pantalla guardada para debug")
            except:
                pass
            
            return False
                
        except Exception as e:
            logger.error(f"Error verificando login: {str(e)}")
            return False
    
    async def is_logged_in(self) -> bool:
        """Verificar si ya estamos logueados"""
        try:
            current_url = self.page.url
            
            # Si no estamos en la página de login, probablemente estamos logueados
            if "login" not in current_url.lower():
                return True
            
            # Verificar elementos que indican que estamos logueados
            logout_button = await self.page.query_selector('a[href*="logout"], button:has-text("Cerrar Sesión")')
            return logout_button is not None
            
        except Exception as e:
            logger.error(f"Error verificando si está logueado: {str(e)}")
            return False