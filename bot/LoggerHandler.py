import logging
import os
from datetime import datetime
from pathlib import Path

def setup_logger(name: str, level: str = "INFO", log_file: str = None) -> logging.Logger:
    """
    Configura y retorna un logger personalizado
    
    Args:
        name: Nombre del logger (usualmente __name__)
        level: Nivel de logging (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        log_file: Archivo donde guardar los logs (opcional)
    """
    
    # Crear directorio de logs si no existe
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Nombre del archivo de log por defecto
    if not log_file:
        timestamp = datetime.now().strftime("%Y%m%d")
        log_file = f"logs/efactura_bot_{timestamp}.log"
    
    # Crear logger
    logger = logging.getLogger(name)
    
    # Evitar duplicar handlers si el logger ya existe
    if logger.handlers:
        return logger
    
    # Configurar nivel
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)
    
    # Formato de los mensajes
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Handler para consola
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # Handler para archivo
    try:
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_handler.setLevel(numeric_level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    except Exception as e:
        logger.warning(f"No se pudo crear el archivo de log: {e}")
    
    return logger

class LoggerHandler:
    """Manejador centralizado de logging para el bot"""
    
    def __init__(self, log_level: str = "INFO"):
        self.log_level = log_level
        self.main_logger = setup_logger("efactura_bot", log_level)
    
    def get_logger(self, name: str) -> logging.Logger:
        """Obtiene un logger configurado para un módulo específico"""
        return setup_logger(name, self.log_level)
    
    def log_session_start(self, username: str):
        """Registra el inicio de una sesión"""
        self.main_logger.info("="*50)
        self.main_logger.info(f"INICIANDO SESIÓN DE eFactura Bot")
        self.main_logger.info(f"Usuario: {username}")
        self.main_logger.info(f"Timestamp: {datetime.now().isoformat()}")
        self.main_logger.info("="*50)
    
    def log_session_end(self, success: bool = True):
        """Registra el fin de una sesión"""
        status = "EXITOSA" if success else "CON ERRORES"
        self.main_logger.info("="*50)
        self.main_logger.info(f"FINALIZANDO SESIÓN - {status}")
        self.main_logger.info(f"Timestamp: {datetime.now().isoformat()}")
        self.main_logger.info("="*50)
    
    def log_error_with_screenshot(self, error_msg: str, screenshot_path: str = None):
        """Registra un error y opcionalmente una captura de pantalla"""
        self.main_logger.error(f"ERROR: {error_msg}")
        if screenshot_path:
            self.main_logger.error(f"Screenshot guardado en: {screenshot_path}")