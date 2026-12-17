import os
from pathlib import Path
from datetime import datetime, timedelta

class Config:
    """Configuración del bot con técnicas anti-detección"""
    BASE_URL = "https://colombia.e-factura.net/"
    #LOGIN_URL = f"{BASE_URL}login"
    FACTURAS_URL = f"{BASE_URL}facturas"
    DOWNLOAD_PATH = "C:\\Users\\SHERNANDEZ03-0344\\Desktop\\DescargasBOT\\2026\\900355964"
    BROWSER_HEADLESS = False  # Mantén False para debug
    TIMEOUT = 60000
    START_PAGE = 1# Cambiar aquí el número de página de inicio
    AUTO_REFRESH_ON_ERROR = True  # True: refresca automáticamente si hay errores
    MAX_ERROR_RETRIES = 30
    BASE_URL1 = "https://colombia.e-factura.net/servlet/SUsrEnt#"

    # ========================================
    # CONFIGURACIÓN DE FECHAS
    # ========================================
    
    # Configuración de fechas por defecto (None = usar automático)
    FECHA_INICIO = '2026-01-01'  # Formato: 'YYYY-MM-DD' ej: '2024-01-15' o None para automático
    FECHA_FIN = '2026-12-09'   # Formato: 'YYYY-MM-DD' ej: '2024-02-15' o None para automático
    
    # Días hacia atrás desde hoy si no se especifica fecha_inicio (solo si FECHA_INICIO es None)
    DIAS_ATRAS_DEFECTO = 30
    
    # Configuración de formato de fechas
    DATE_INPUT_FORMAT = '%d-%m-%Y'  # Formato para inputs del sistema (DD-MM-YYYY)
    DATE_API_FORMAT = '%Y-%m-%d'    # Formato de entrada de fechas (YYYY-MM-DD)
    
    # Selectores de fecha específicos del sitio
    FECHA_INICIO_INPUT = 'input[name="RS_FACT_IN_DATE_Begin"]'
    FECHA_FIN_INPUT = 'input[name="RS_FACT_IN_DATE_End"]'
    
    # ========================================
    # FILTRO POR NIT DEL EMISOR
    # ========================================

    # NIT del emisor a filtrar (solo dígitos/texto tal como lo espera el sitio).
    # None o '' = NO aplicar este filtro (el bot funciona como antes).
    # Ejemplo: NIT_EMISOR = '98394893984'
    NIT_EMISOR = '900355964'

    # Selectores específicos del sitio para el filtro de NIT emisor
    NIT_EMISOR_CHECKBOX = '#RS_SENDERCIF'
    NIT_EMISOR_INPUT = '#RS_SENDERCIF_Field'

    # ========================================
    # BÚSQUEDA MASIVA POR NÚMERO DE DOCUMENTO (MainMasivo.py)
    # ========================================

    # Se abre UN navegador por cada usuario de get_cuentas() (el sitio solo
    # permite una sesión por usuario). Pestañas en paralelo dentro de cada
    # navegador (misma sesión). Súbelo a 2 si el sitio lo tolera.
    PESTANAS_POR_NAVEGADOR = 1

    # Archivo con los documentos a buscar, uno por línea:
    #   DISP209            -> usa NIT_EMISOR de arriba
    #   DISP209;89898      -> usa ese NIT para ese documento
    # Líneas vacías o que empiezan con # se ignoran.
    DOCUMENTOS_FILE = str(Path(__file__).parent / "documentos.txt")

    # Reintentos por documento si falla la búsqueda/descarga
    REINTENTOS_DOCUMENTO = 2

    # Selectores del filtro por número de documento
    NUM_DOCUMENTO_CHECKBOX = '#RS_FACTNAME'
    NUM_DOCUMENTO_INPUT = '#RS_FACTNAME_Field'
    FECHA_CHECKBOX = '#RS_FACTDATE'
    FECHA_IN_CHECKBOX = '#RS_FACT_IN_DATE'

    @classmethod
    def get_nit_emisor(cls):
        """Devuelve el NIT del emisor limpio, o None si no está configurado"""
        nit = cls.NIT_EMISOR
        if nit is None:
            return None
        nit = str(nit).strip()
        return nit or None

    # ========================================
    # MÉTODOS PARA OBTENER FECHAS
    # ========================================
    
    @classmethod
    def get_fecha_inicio(cls) -> str:
        """Obtener fecha de inicio en formato YYYY-MM-DD"""
        if cls.FECHA_INICIO:
            return cls.FECHA_INICIO
        else:
            # Calcular automáticamente
            fecha = datetime.now() - timedelta(days=cls.DIAS_ATRAS_DEFECTO)
            return fecha.strftime(cls.DATE_API_FORMAT)
    
    @classmethod
    def get_fecha_fin(cls) -> str:
        """Obtener fecha de fin en formato YYYY-MM-DD"""
        if cls.FECHA_FIN:
            return cls.FECHA_FIN
        else:
            # Usar fecha actual
            return datetime.now().strftime(cls.DATE_API_FORMAT)
    
    @classmethod
    def get_fecha_range_info(cls) -> dict:
        """Obtener información completa del rango de fechas"""
        fecha_inicio = cls.get_fecha_inicio()
        fecha_fin = cls.get_fecha_fin()
        
        # Calcular días del rango
        inicio_dt = datetime.strptime(fecha_inicio, cls.DATE_API_FORMAT)
        fin_dt = datetime.strptime(fecha_fin, cls.DATE_API_FORMAT)
        dias_rango = (fin_dt - inicio_dt).days + 1
        
        return {
            'fecha_inicio': fecha_inicio,
            'fecha_fin': fecha_fin,
            'fecha_inicio_formatted': inicio_dt.strftime(cls.DATE_INPUT_FORMAT),
            'fecha_fin_formatted': fin_dt.strftime(cls.DATE_INPUT_FORMAT),
            'dias_rango': dias_rango,
            'es_automatico': cls.FECHA_INICIO is None or cls.FECHA_FIN is None
        }

    # ========================================
    # RESTO DE LA CONFIGURACIÓN (sin cambios)
    # ========================================
    
    # Credenciales
    USERNAME = os.getenv('EFACTURA_USERNAME', 'shernanb')
    PASSWORD = os.getenv('EFACTURA_PASSWORD', 'Samuel1023622477*')

    # Credenciales usuario 2 (segundo navegador de MainMasivo.py)
    # Déjalo vacío ('') para trabajar solo con el usuario 1.
    USERNAME_2 = os.getenv('EFACTURA_USERNAME_2', 'sdelgada')
    PASSWORD_2 = os.getenv('EFACTURA_PASSWORD_2', 'Savia.2022')

    @classmethod
    def get_cuentas(cls) -> list:
        """Usuarios configurados para la búsqueda masiva: [(usuario, clave), ...]"""
        cuentas = [(cls.USERNAME, cls.PASSWORD), (cls.USERNAME_2, cls.PASSWORD_2)]
        return [(u, p) for u, p in cuentas if u and p]

    # Configuración de logging
    LOG_FILE = 'efactura_bot.log'
    LOG_LEVEL = 'INFO'

    # Configuración anti-detección del navegador
    BROWSER_ARGS = [
        '--no-sandbox',
        '--disable-dev-shm-usage',
        '--disable-blink-features=AutomationControlled',
        '--exclude-switches=enable-automation',
        '--disable-extensions',
        '--disable-plugins-discovery',
        '--disable-web-security',
        '--disable-features=VizDisplayCompositor',
        '--no-first-run',
        '--no-service-autorun',
        '--no-default-browser-check',
        '--password-store=basic',
        '--use-mock-keychain',
        '--disable-component-update',
        '--disable-default-apps',
        '--disable-device-discovery-notifications',
        '--disable-domain-reliability',
        '--disable-background-timer-throttling',
        '--disable-client-side-phishing-detection',
        '--disable-hang-monitor',
        '--disable-popup-blocking',
        '--disable-prompt-on-repost',
        '--disable-sync',
        '--disable-translate',
        # NUEVAS FLAGS ANTI-DETECCIÓN
        '--disable-automation',
        '--disable-background-networking',
        '--disable-backgrounding-occluded-windows',
        '--disable-renderer-backgrounding',
        '--disable-field-trial-config',
        '--disable-ipc-flooding-protection',
        '--enable-features=NetworkService,NetworkServiceLogging',
        '--force-color-profile=srgb',
        '--metrics-recording-only',
        '--use-fake-device-for-media-stream',
        '--use-fake-ui-for-media-stream',
    ]

    # Viewport realista
    VIEWPORT = {'width': 1366, 'height': 768}

    # User-Agent realista y actual
    USER_AGENT = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'

    # Headers HTTP realistas
    HTTP_HEADERS = {
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Cache-Control': 'max-age=0',
    }