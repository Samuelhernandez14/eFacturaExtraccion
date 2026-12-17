"""
Búsqueda masiva de facturas por número de documento + NIT emisor, en varias pestañas en paralelo.

- Abre un navegador por cada usuario de Config.get_cuentas() (el sitio permite
  una sola sesión por usuario) y, en cada uno, Config.PESTANAS_POR_NAVEGADOR pestañas.
- Todas las pestañas de todos los navegadores toman documentos de una cola compartida, busca SIN fechas,
  filtrando por número de documento y NIT, y descarga el resultado.
- Al final escribe un reporte CSV en la carpeta de descargas.

Uso:  python MainMasivo.py            (lee Config.DOCUMENTOS_FILE)
      python MainMasivo.py otro.txt   (lee el archivo indicado)
"""
import asyncio
import csv
import re
import sys
from datetime import datetime
from pathlib import Path

from Config import Config
from LoggerHandler import setup_logger
from efacturaBot import EFacturaBot
from FacturaHandler import FacturaHandler
from downloadHandler import DownloadHandler

logger = setup_logger(__name__)


def leer_documentos(ruta: str) -> list:
    """Lee 'NUMERO' o 'NUMERO;NIT' (también acepta coma o tabulación) por línea."""
    documentos, vistos = [], set()
    for linea in Path(ruta).read_text(encoding="utf-8-sig").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        partes = [p.strip() for p in re.split(r"[;,\t]", linea)]
        numero = partes[0]
        nit = partes[1] if len(partes) > 1 and partes[1] else Config.get_nit_emisor()
        if (numero, nit) in vistos:
            continue
        vistos.add((numero, nit))
        documentos.append({"numero": numero, "nit": nit})
    return documentos


class Worker:
    """Una pestaña del navegador procesando documentos de la cola."""

    def __init__(self, wid: str, page, home_url: str):
        self.wid = wid
        self.page = page
        self.home_url = home_url
        self.factura = FacturaHandler(page)
        self.download = DownloadHandler(page)
        self.tag = f"[Pestaña {wid}]"

    async def ir_al_listado(self):
        """Deja la pestaña en el formulario de 'Listado de facturas recibidas'."""
        # OJO: nunca usar page.goto(): la URL tras login es SLoginNew y recargarla
        # cierra la sesión. Igual que el flujo original: quedarse en la página y,
        # si el formulario no está, volver por el menú "Listado de facturas recibidas".
        formulario = self.page.locator(Config.NUM_DOCUMENTO_CHECKBOX)

        # 1. Tras cerrar el diálogo de descarga la página tarda un poco: esperar el formulario
        try:
            await formulario.wait_for(state="visible", timeout=8000)
            return
        except Exception:
            pass

        # 2. Puede haber quedado el diálogo abierto: Escape y esperar otra vez
        await self.page.keyboard.press("Escape")
        try:
            await formulario.wait_for(state="visible", timeout=5000)
            return
        except Exception:
            pass

        # 3. Último recurso: volver por el menú
        logger.warning(f"{self.tag} Formulario no visible, volviendo por el menú...")
        if not await self.factura.navigate_to_facturas():
            raise RuntimeError("No se pudo abrir el listado de facturas")

    async def procesar(self, doc: dict) -> dict:
        numero, nit = doc["numero"], doc["nit"]
        logger.info(f"{self.tag} 🔎 Buscando {numero} (NIT {nit or '-'})")

        await self.ir_al_listado()
        await self.factura.set_documento_filter(numero, nit)
        if not await self.factura.search_facturas():
            raise RuntimeError("Falló el botón buscar")

        # ¿Hay resultados?
        seleccionar = self.page.get_by_role("link", name="Seleccionar todo", exact=True)
        try:
            await seleccionar.wait_for(state="visible", timeout=8000)
        except Exception:
            logger.warning(f"{self.tag} ⚠️ {numero}: sin resultados")
            return {"estado": "NO_ENCONTRADA", "archivos": ""}

        safe = re.sub(r"[^\w\-]", "_", numero)
        self.download.filename_prefix = safe
        resultado = await self.download._download_single_page(1)
        if not resultado.get("success"):
            raise RuntimeError(resultado.get("error", "Descarga fallida"))

        archivos = ", ".join(f["filename"] for f in resultado.get("files", []))
        logger.info(f"{self.tag} ✅ {numero} descargada: {archivos}")
        return {"estado": "DESCARGADA", "archivos": archivos}

    async def run(self, cola: asyncio.Queue, resultados: list, total: int):
        await self.download.setup_stealth_mode()
        while True:
            try:
                doc = cola.get_nowait()
            except asyncio.QueueEmpty:
                break

            res = {"estado": "ERROR", "archivos": "", "detalle": ""}
            for intento in range(1, Config.REINTENTOS_DOCUMENTO + 2):
                try:
                    res = await self.procesar(doc)
                    break
                except Exception as e:
                    res = {"estado": "ERROR", "archivos": "", "detalle": str(e)}
                    logger.error(f"{self.tag} ❌ {doc['numero']} intento {intento}: {e}")
                    if self.page.is_closed():
                        break
                    # Cerrar el diálogo de descarga si quedó abierto (sin recargar la página)
                    try:
                        await self.download._close_dialog_in_iframe()
                    except Exception:
                        pass

            if self.page.is_closed():
                # Navegador cerrado: devolver el documento a la cola y dejar de trabajar
                cola.put_nowait(doc)
                cola.task_done()
                logger.error(f"{self.tag} 🛑 Navegador cerrado, esta pestaña se detiene")
                return

            resultados.append({**doc, "pestaña": self.wid, **res})
            logger.info(f"{self.tag} 📊 Progreso: {len(resultados)}/{total}")
            cola.task_done()


async def abrir_navegador(n: int, usuario: str, clave: str):
    """Abre un navegador, hace login con ese usuario y devuelve (bot, workers)."""
    bot = EFacturaBot()
    await bot.initialize()
    if not await bot.login(usuario, clave):
        logger.error(f"❌ [Usuario {n}] Login fallido para {usuario}")
        await bot.close()
        return None, []

    home_url = bot.page.url or Config.BASE_URL1
    logger.info(f"✅ [Usuario {n}] {usuario} logueado - {home_url}")

    pages = [bot.page]
    for _ in range(max(1, Config.PESTANAS_POR_NAVEGADOR) - 1):
        p = await bot.context.new_page()
        p.set_default_timeout(30000)
        pages.append(p)

    workers = [Worker(f"U{n}-P{i + 1}", p, home_url) for i, p in enumerate(pages)]
    return bot, workers


async def main(ruta_docs: str):
    documentos = leer_documentos(ruta_docs)
    if not documentos:
        print(f"❌ No hay documentos en {ruta_docs}")
        return

    cuentas = Config.get_cuentas()
    if not cuentas:
        print("❌ No hay usuarios configurados en Config.py")
        return
    if len(cuentas) < 2:
        print("⚠️  Solo hay 1 usuario configurado: se abrirá UN navegador.")
        print("    Para descargar de a dos, llena USERNAME_2 y PASSWORD_2 en Config.py")
    print(f"📄 {len(documentos)} documentos | {len(cuentas)} navegador(es) "
          f"x {Config.PESTANAS_POR_NAVEGADOR} pestaña(s)")

    download_dir = Path(Config.DOWNLOAD_PATH)
    download_dir.mkdir(parents=True, exist_ok=True)

    bots = []
    resultados = []
    inicio = datetime.now()
    try:
        # Login de todos los usuarios en paralelo (un navegador por usuario)
        abiertos = await asyncio.gather(
            *(abrir_navegador(n, u, c) for n, (u, c) in enumerate(cuentas, start=1)),
            return_exceptions=True,
        )
        workers = []
        for n, r in enumerate(abiertos, start=1):
            if isinstance(r, Exception):
                logger.error(f"❌ [Usuario {n}] Error abriendo navegador: {r}")
                continue
            bot, ws = r
            if bot:
                bots.append(bot)
                workers.extend(ws)

        if not workers:
            print("❌ ERROR DE LOGIN: ningún usuario pudo entrar")
            return
        print(f"🚀 Trabajando con {len(workers)} pestaña(s) en total")

        cola = asyncio.Queue()
        for d in documentos:
            cola.put_nowait(d)

        async def arrancar(w: Worker, retraso: float):
            await asyncio.sleep(retraso)  # escalonar el arranque para no saturar el sitio
            await w.run(cola, resultados, len(documentos))

        await asyncio.gather(*(arrancar(w, i * 5) for i, w in enumerate(workers)))

        # Documentos que nadie alcanzó a procesar (p. ej. se cerraron los navegadores)
        while not cola.empty():
            d = cola.get_nowait()
            resultados.append({**d, "pestaña": "-", "estado": "PENDIENTE", "archivos": "",
                               "detalle": "No se procesó: navegador cerrado"})

    except KeyboardInterrupt:
        print("\n⏹️ Proceso cancelado por el usuario")
    finally:
        for bot in bots:
            await bot.close()
        if resultados:
            reporte = download_dir / f"reporte_masivo_{inicio.strftime('%Y%m%d_%H%M%S')}.csv"
            with open(reporte, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.DictWriter(f, fieldnames=["numero", "nit", "estado", "archivos", "detalle", "pestaña"],
                                   delimiter=";", extrasaction="ignore")
                w.writeheader()
                w.writerows(resultados)

            conteo = {}
            for r in resultados:
                conteo[r["estado"]] = conteo.get(r["estado"], 0) + 1
            print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
            print(f"📊 RESUMEN ({datetime.now() - inicio})")
            for estado, n in conteo.items():
                print(f"   {estado}: {n}")
            print(f"   📝 Reporte: {reporte}")
            print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")


if __name__ == "__main__":
    ruta = sys.argv[1] if len(sys.argv) > 1 else Config.DOCUMENTOS_FILE
    if not Path(ruta).exists():
        Path(ruta).write_text("# Un documento por línea. Opcional: NUMERO;NIT\nDISP209\n", encoding="utf-8")
        print(f"📝 Se creó {ruta}: agrega los números de documento y vuelve a ejecutar.")
        sys.exit(0)
    asyncio.run(main(ruta))
