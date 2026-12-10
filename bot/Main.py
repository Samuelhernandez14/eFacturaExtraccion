import asyncio
import os
from pathlib import Path
from datetime import datetime, timedelta

from Config import Config
from LoggerHandler import setup_logger
from efacturaBot import EFacturaBot

logger = setup_logger(__name__)


async def main():
    """Función principal automatizada con manejo mejorado de descargas"""
    bot = EFacturaBot()
    
    try:
        # Verificar que la carpeta de descargas existe y es escribible
        download_dir = Path(Config.DOWNLOAD_PATH)
        download_dir.mkdir(parents=True, exist_ok=True)
        
        # Verificar permisos de escritura
        test_file = download_dir / "test_write.tmp"
        try:
            test_file.write_text("test")
            test_file.unlink()           
        except Exception as e:
            logger.error(f"❌ No se puede escribir en la carpeta de descargas: {e}")
            print(f"❌ ERROR: No se puede escribir en {download_dir}")
            return
        
        # Inicializar bot
        await bot.initialize()   
        
        
        if await bot.login(Config.USERNAME, Config.PASSWORD):
        
            # ========================================
            # USAR FECHAS DEL CONFIG
            # ========================================
            fecha_info = Config.get_fecha_range_info()
            fecha_inicio = fecha_info['fecha_inicio']
            fecha_fin = fecha_info['fecha_fin']
            
         
            
            logger.info(f"📅 Descargando facturas del {fecha_inicio} al {fecha_fin} ({fecha_info['dias_rango']} días)")
            nit_emisor = Config.get_nit_emisor()
            logger.info(f"🏢 Filtro NIT emisor: {nit_emisor or '(sin filtro)'}")
            
            # Contar archivos antes de la descarga
            files_before = len(list(download_dir.glob('*.zip')))
            
            # Descargar facturas usando las fechas del config
            result = await bot.download_facturas(fecha_inicio, fecha_fin, nit_emisor)
            
            # Verificar después de la descarga
            files_after = len(list(download_dir.glob('*.zip')))
            new_files = files_after - files_before
            
            if result["success"]:
                print(f"\n🎉 ¡DESCARGA COMPLETADA EXITOSAMENTE!")
                print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
                print(f"📊 RESUMEN:")
                print(f"   📋 Total facturas procesadas: {result.get('downloaded', 0)}")
                print(f"   📁 Archivos nuevos en carpeta: {new_files}")
                print(f"   🗂️  Ubicación: {result.get('download_path', download_dir)}")
                print(f"   📅 Período: {fecha_inicio} → {fecha_fin} ({fecha_info['dias_rango']} días)")
                print(f"   🏢 NIT emisor: {nit_emisor or '(sin filtro)'}")
                print(f"   ⚙️  Fechas: {'Automáticas' if fecha_info['es_automatico'] else 'Configuradas manualmente'}")
                
                # Mostrar archivos específicos si están en el resultado
                if result.get("files"):
                    print(f"   📄 Archivos descargados:")
                    for file_info in result["files"]:
                        size_mb = file_info.get('size', 0) / (1024 * 1024)
                        print(f"      • {file_info['filename']} ({size_mb:.2f} MB)")
                
                if result.get("errors"):
                    print(f"   ⚠️  Errores encontrados: {len(result['errors'])}")
                    for i, error in enumerate(result["errors"][:3], 1):
                        print(f"      {i}. {error}")
                    if len(result["errors"]) > 3:
                        print(f"      ... y {len(result['errors']) - 3} errores más")
                
                print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
                
                # Mostrar archivos recientes en la carpeta
                await show_recent_downloads(download_dir)
                
            else:
                print(f"\n❌ ERROR EN LA DESCARGA:")
                print(f"   🚨 {result.get('error', 'Error desconocido')}")
                print(f"   💡 Revisa los logs para más detalles")
                
                # Información adicional para debug
                logger.error(f"Resultado completo: {result}")
                
        else:
            print(f"\n❌ ERROR DE LOGIN:")
            print(f"   🚨 No se pudo autenticar con las credenciales configuradas")
            print(f"   👤 Usuario: {Config.USERNAME}")
            print(f"   💡 Verifica las credenciales en Config.py")
    
    except KeyboardInterrupt:
        logger.info("⏹️ Proceso interrumpido por el usuario")
        print(f"\n⏹️ Proceso cancelado por el usuario")
        
    except Exception as e:
        logger.error(f"❌ Error en proceso principal: {str(e)}")
        print(f"\n❌ ERROR INESPERADO:")
        print(f"   🚨 {str(e)}")
        print(f"   💡 Revisa el archivo de log: {Config.LOG_FILE}")
        
        # Debug adicional
        import traceback
        logger.error(f"Traceback completo: {traceback.format_exc()}")
        
    finally:
        await bot.close()
        logger.info("🔚 Bot finalizado")

async def show_recent_downloads(download_dir: Path):
    """Mostrar archivos descargados recientemente"""
    try:
        current_time = datetime.now().timestamp()
        recent_files = []
        
        # Buscar archivos de los últimos 30 minutos
        for file_path in download_dir.glob('*'):
            if file_path.is_file():
                file_age = current_time - file_path.stat().st_mtime
                if file_age < 1800:  # 30 minutos
                    recent_files.append({
                        'path': file_path,
                        'age': file_age
                    })
        
        # Ordenar por más reciente
        recent_files.sort(key=lambda x: x['age'])
        
        if recent_files:
            print(f"📄 ARCHIVOS DESCARGADOS RECIENTEMENTE:")
            for file_info in recent_files[:10]:  # Mostrar máximo 10
                file_path = file_info['path']
                size_mb = file_path.stat().st_size / (1024 * 1024)
                age_min = int(file_info['age'] / 60)
                print(f"   📄 {file_path.name} ({size_mb:.1f} MB, hace {age_min} min)")
        else:
            print(f"ℹ️  No hay archivos recientes en la carpeta de descargas")
            
            # Mostrar archivos existentes para referencia
            all_files = list(download_dir.glob('*'))
            if all_files:
                print(f"📁 Archivos existentes en la carpeta ({len(all_files)}):")
                for file in all_files[-5:]:  # Últimos 5
                    if file.is_file():
                        size_mb = file.stat().st_size / (1024 * 1024)
                        print(f"   📄 {file.name} ({size_mb:.1f} MB)")
            
    except Exception as e:
        logger.error(f"Error mostrando archivos recientes: {str(e)}")

def check_dependencies():
    """Verificar que todas las dependencias están disponibles"""
    try:
        import playwright
        logger.info("✅ Playwright disponible")
        
        # Verificar configuración
        if not hasattr(Config, 'USERNAME') or not Config.USERNAME:
            print("❌ ERROR: USERNAME no configurado en Config.py")
            return False
            
        if not hasattr(Config, 'PASSWORD') or not Config.PASSWORD:
            print("❌ ERROR: PASSWORD no configurado en Config.py")
            return False
            
        if not hasattr(Config, 'DOWNLOAD_PATH') or not Config.DOWNLOAD_PATH:
            print("❌ ERROR: DOWNLOAD_PATH no configurado en Config.py")
            return False
            
        logger.info("✅ Configuración verificada")
        return True
        
    except ImportError as e:
        print(f"❌ ERROR: Dependencia faltante: {e}")
        print("💡 Instala con: pip install playwright")
        return False

if __name__ == "__main__":
    print("🤖 BOT DE DESCARGA DE FACTURAS E-FACTURA COLOMBIA")
    print("=" * 55)
    
    # Verificar dependencias primero
    if not check_dependencies():
        print("❌ Verifica las dependencias y configuración antes de continuar")
        exit(1)
    
    print(f"🌐 Sitio: {getattr(Config, 'BASE_URL', 'No configurado')}")
    print(f"👤 Usuario: {getattr(Config, 'USERNAME', 'No configurado')}")
    print(f"📁 Descarga en: {getattr(Config, 'DOWNLOAD_PATH', 'No configurado')}")
    print(f"📝 Log en: {getattr(Config, 'LOG_FILE', 'No configurado')}")
    print("=" * 55)
    print()
    
    # Crear directorio de descargas
    try:
        download_path = Path(Config.DOWNLOAD_PATH)
        download_path.mkdir(parents=True, exist_ok=True)
        print(f"✅ Carpeta de descargas preparada: {download_path.absolute()}")
    except Exception as e:
        print(f"❌ Error creando carpeta de descargas: {e}")
        exit(1)
    
    # Ejecutar bot
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️ Programa interrumpido por el usuario")
    except Exception as e:
        print(f"\n❌ Error ejecutando programa: {e}")
        logger.error(f"Error crítico: {e}")