#!/usr/bin/env python3
"""
Clasificador semántico oficial de categorías para el Catálogo Digital Krash Depot.

Clasifica cada artículo según su DESCRIPCIÓN y tipo de producto (no solo por prefijo ERP),
siguiendo las categorías oficiales de krash-depot.com:
  1. Línea blanca
  2. Video
  3. Audio
  4. Tecnología
  5. Telefonía
  6. Hogar y Decoración
  7. Bodegón
  8. Cocinas
  9. Ferretería
  10. Línea Menor
  11. Papelería y Oficina
  12. Viaje y Recreación
"""

import re
import unicodedata


def _norm_text(text: str) -> str:
    s = (text or "").upper()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s).strip()


VOLTAGE_PROTECTOR_RE = re.compile(
    r"\b(?:PRO-)?PROTECTOR\s+(?:DE\s+VOLTAJE|D/\s*VOLTAJE|VOLTAJE|DE\s+AIRE\s+ACONDICIONADO|"
    r"A/A|DE\s+NEVERA|DE\s+EQUIPOS\s+ELECTRONICOS|PARA\s+EQUIPOS\s+ELECTRONICOS|"
    r"ELECTRONICO\s+MULTIPROPOSITO|MULTIUSO\s+\d+V)\b"
)


# Reglas semánticas ordenadas por prioridad (descripción + tipo de producto)
RULES = [
    # 1. Bodegón (solo si es explícitamente licor/alimento — los artículos BOD se clasifican directo abajo)
    ("Bodegón", re.compile(
        r"\b(RON |WHISKY|WHISKEY|VODKA|GINEBRA|TEQUILA|CERVEZA|CHAMPAGNE|"
        r"ESPUMANTE|SANGRIA|BRANDY|COGNAC|PROSECCO|AGUARDIENTE|REFRESCO|GASEOSA|"
        r"AGUA MINERAL|GATORADE|RED BULL|GALLETAS DE SODA|DORITOS|PRINGLES|"
        r"YUKERY|CORONITA|BUCHANAN|OLD PARR|JOHNNIE WALKER|CHIVAS|GORDONS|SMIRNOFF|ABSOLUT|BELVITA)\b"
    )),

    # 2. Video (TVs, soportes de TV, proyectores, TV Box, decodificadores)
    ("Video", re.compile(
        r"(?:^LED \d{2}\b|\b(?:TELEVISOR|SMART TV|GOOGLE TV|ANDROID TV|QLED|OLED|UHD|LED \d{2}\s*(?:\"|''|PULG)|"
        r"BASE P/TV|BASE PARA TV|BASES PARA TV|SOPORTE P/TV|SOPORTE PARA TV|SOPORTE TV|"
        r"PROYECTOR|TV BOX|CHROMECAST|FIRE TV|ROKU|DECODIFICADOR|ANTENA TV|ANTENA HD|"
        r"CONTROL REMOTO UNIVERSAL|CONTROL REMOTO P/TV|CABLE HDMI)\b)"
    )),

    # 3. Audio (bocinas, cornetas, barras de sonido, audífonos, radios, amplificadores)
    ("Audio", re.compile(
        r"\b(BOCINA|BOCINAS|CORNETA|PARLANTE|ALTAVOZ|SOUNDBAR|BARRA DE SONIDO|"
        r"SUBWOOFER|AMPLIFICADOR|AUDIFONO|AUDIFONOS|AURICULAR|AIRPODS|EARBUDS|HEADSET|"
        r"RADIO PORTATIL|RADIORRELOJ|EQUIPO DE SONIDO|EQUIPO P/ AUTO|"
        r"REPRODUCTOR MP3|REPRODUCTOR DE AUTO|TWEETER|MEGAFONO|KARAOKE)\b"
    )),

    # 4. Telefonía (EXCLUSIVAMENTE teléfonos / celulares / smartphones / iPhones — sin accesorios)
    ("Telefonía", re.compile(
        r"^(CELULAR\b|SMARTPHONE\b|TELEFONO\b|APPLE IPHONE\b|IPHONE\b|SAMSUNG GALAXY [ASMZ]\d|HONOR [X\d]|INFINIX\b|TECNO\b|XIAOMI REDMI\b|MOTO [GE]\d)"
    )),

    # 5. Tecnología (laptops, PCs, tablets, monitores, impresoras, routers, cámaras, micrófonos, almacenamiento, gaming Y accesorios móviles: cargadores, cables, powerbanks, soportes, estabilizadores, smartwatches, forros de celular)
    ("Tecnología", re.compile(
        r"\b(LAPTOP|NOTEBOOK|COMPUTADOR|ALL IN ONE|DESKTOP|MINI PC|TABLET|IPAD|"
        r"MONITOR|IMPRESORA|IMPRESORA MULTIFUNCIONAL|ESCANER|TINTA EPSON|TINTA CANON|CARTUCHO|"
        r"ROUTER|MODEM|REPETIDOR WI-?FI|EXTENSOR WI-?FI|SWITCH RED|ACCESS POINT|"
        r"ADAPTADOR USB|ADAPTADOR WI-?FI|TARJETA DE RED|HUB USB|DOCKING|"
        r"CAMARA DE SEG|CAMARA WI-?FI|CAMARA IP|TAPO|EZVIZ|CCTV|DVR|NVR|WEBCAM|"
        r"MICROFONOS?|LAVALIER|"
        r"TECLADO|(?<!MINIE )(?<!MINNIE )(?<!MICKEY )MOUSE|RATON|ALFOMBRILLA MOUSE|MOUSEPAD|"
        r"MEMORIA MICRO SD|MICRO SD|PENDRIVE|FLASH DRIVE|DISCO DURO|SSD|RAM DDR|"
        r"UPS|REGULADOR DE VOLTAJE P/PC|"
        r"PLAYSTATION|PS5|PS4|XBOX|NINTENDO|CONSOLA DE VIDEOJUEGO|CONTROL GAMER|SILLA GAMER|GAMING|"
        r"CARGADOR|TACO IPHONE|TACO MICCEL|TACO MICCELL|TACO/CARGADOR|CUBO CARGADOR|MAGSAFE|"
        r"CABLE CARGA|CABLE IPHONE|CABLE MICCELL|CABLE TIPO C|CABLE TRENZADO|CABLE USB|CABLE LIGHTNING|CABLE MICRO|CABLE V8|CABLE YOOBAO|CABLE DE DATOS|"
        r"POWER BANK|POWERBANK|BATERIA PORTATIL|BATERIA PARA YEZZ|BATERIA PARA CELULAR|"
        r"FORRO DE SILICON PARA TELEFONO|ESTUCHE P/CEL|VIDRIO TEMPLADO|PROTECTOR DE PANTALLA|"
        r"SOPORTE DE TELEFONO|SOPORTE MAGNETICO PARA CARRO|BASE DE CARRO|BASE DE MOTOCICLETA|"
        r"ESTABILIZADOR|GIMBAL|TRIPODE|BASE DE CARRO|SELFIE|ARO DE LUZ|SMARTWATCH|SMART WATCH|RELOJ INTELIGENTE|"
        r"APPLE WATCH|AIRTAG|LENTES INTELIGENTES)\b"
    )),

    # 6. Línea blanca (electrodomésticos mayores: A/A, neveras, congeladores, lavadoras, secadoras, enfriadores, vitrinas, vineras y deshumidificadores)
    ("Línea blanca", re.compile(
        r"\b(A/A|AIRE ACONDICIONADO|AIRE VENTANA|SPLIT|FAN COIL|PISO TECHO|CASSETTE \d|"
        r"(?:PRO-)?DESHUMI(?:DI)?FICADOR\w*|"
        r"NEVERA\w*|REFRIGERADOR\w*|CONGELADOR\w*|FREEZER|ENFRIADOR\w*|DISPENSADOR DE AGUA|"
        r"BEBEDERO|VINOTECA\w*|VINERA\w*|VITRINA VERTICAL|CAVA DE VINO|FABRICADOR DE HIELO|HIELERA ELECTRICA|"
        r"LAVADORA\w*|SECADORA DE ROPA|LAVASECADORA\w*|CENTRO DE LAVADO|LAVAVAJILLAS)\b"
    )),

    # 7. Cocinas (EXCLUSIVAMENTE cocinas, topes de empotrar, fregaderos, griferías de cocina, campanas extractoras y hornos empotrables)
    ("Cocinas", re.compile(
        r"^(COCINA\b|ESTUFA\b|TOPE\b|HORNO\b.*(?:EMPOTR|\bGAS\b|\b(?:60|90)\s*CM\b|\b24\")|CAMPANA\b|EXTRACTOR D/GRASA|EXTRATOR DE GRASA|FREGADERO|KIT DE FREGADERO|GRIFO\b|GRIFERIA\b)|"
        r"\b(TOPE DE COCINA|TOPE A GAS|TOPE ELECTRICO|TOPE VITROCERAMICA|TOPE DE INDUCCION|"
        r"HORNO EMPOTRABLE|HORNO DE EMPOTRAR|HORNO DE GAS|HORNO A GAS|"
        r"CAMPANA EXTRACTORA|CAMPANA DE COCINA|CAMPANA CHIMENEA|EXTRACTOR D/GRASA|EXTRATOR DE GRASA|"
        r"FREGADERO|LAVA COPAS)\b"
    )),

    # 8. Ferretería (herramientas, hidrojets, bombas, estaciones de energía, lubricantes/aditivos, protectores voltaje, electricidad, cajas fuertes)
    ("Ferretería", re.compile(
        r"\b(TALADRO|ROTOMARTILLO|ESMERIL|AMOLADORA|SIERRA|CALADORA|LIJADORA|CEPILLO ELECTRICO|"
        r"DESTORNILLADOR|ATORNILLADOR|LLAVE DE IMPACTO|LLAVE INGLESA|JUEGO DE DADOS|RACHET|"
        r"ALICATE|PINZA DE PRESION|MARTILLO|SERRUCHO|CINCEL|NIVEL|CINTA METRICA|FLEXOMETRO|"
        r"BROCA|BROCAS|DISCO DE CORTE|DISCO ABRASIVO|ELECTRODO|SOLDADOR|CAUTIN|PISTOLA DE CALOR|"
        r"PISTOLA DE SILICON|PISTOLA DE PINTAR|COMPRESOR DE AIRE|HIDROJET|HIDROLAVADORA|"
        r"BOMBA DE AGUA|BOMBA PERIFERICA|BOMBA DE FILTRO|BOMPA DE FILTRO|MOTOBOMBA|"
        r"PLANTA ELECTRICA|GENERADOR|ESTACION DE BATERIA|ESTACION DE ENERGIA|BATERRY PACK|PANEL SOLAR|"
        r"MOTOSIERRA|DESMALEZADORA|PODADORA|SOPLADORA|"
        r"BATERIA DE IONES|BATERIA 20V|BATERIA 12V|CARGADOR DE BATERIA 20V|INGCO|TOTAL TOOLS|"
        r"BOLSO DE HERRAMIENTAS|CAJA DE HERRAMIENTAS|ESCALERA|CARRETILLA|"
        r"CANDADO|CERRADURA|BISAGRA|TORNILLO|CLAVO|CINTA AISLANTE|TEFLON|"
        r"PROTECTOR DE VOLTAJE|PROTECTOR DE AIRE|PROTECTOR DE NEVERA|PROTECTOR DE EQUIPOS|"
        r"REGLETA|EXTENSION ELECTRICA|TOMACORRIENTE|INTERRUPTOR|BREAKER|BOMBILLO|REFLECTOR|"
        r"ADITIVO|LUBRICANTE|ACEITE DE MOTOR|REFRIGERANTE|LIGA DE FRENO|LIMPIA INYECTOR|"
        r"GATO HIDRAULICO|CAJA FUERTE|CAJA D/SEGURIDAD|BATERIAS ALCALINAS|PILAS AA|PILAS AAA|"
        r"MANGUERA|LLAVE DE PASO|VALVULA|TUBERIA)\b"
    )),

    # 9. Línea Menor (pequeños electrodomésticos y cuidado personal)
    ("Línea Menor", re.compile(
        r"\b(LICUADORA|CAFETERA|FREIDORA|AIR FRYER|MICROONDAS|HORNO ELECTRICO|HORNO TOSTADOR|"
        r"TOSTADORA|SANDWICHERA|WAFLERA|BATIDORA|PROCESADOR DE ALIMENTOS|PICATODO|"
        r"EXTRACTOR DE JUGO|EXPRIMIDOR ELECTRICO|HERVIDOR|TETERA ELECTRICA|ESPUMADOR|"
        r"ARROCERA|OLLA DE PRESION ELECTRICA|OLLA MULTIUSO|MULTICOOKER|ASADOR|PARRILLERA|"
        r"FUENTE CHOCOLATERA|MAQUINA DE COTUFA|PALOMITERA|MAQUINA DE HIELO|"
        r"PLANCHA DE VAPOR|PLANCHA SECA|PLANCHA DE ROPA|VAPORIZADOR DE PRENDAS|"
        r"ASPIRADORA|ROBOT ASPIRADOR|LIMPIADOR DE MANCHAS|MAQUINA DE COSER|"
        r"VENTILADOR|ABANICO|CIRCULADOR DE AIRE|ENFRIADOR DE AIRE|HUMIDIFICADOR|"
        r"CALENTADOR DE AGUA|TERMOTANQUE|DUCHA ELECTRICA|"
        r"SECADOR DE CABELLO|PLANCHA DE CABELLO|RIZADOR|CEPILLO SECADOR|CEPILLO ALISADOR|"
        r"AFEITADORA|BARBERA|CORTADORA DE CABELLO|RECORTADORA|TRIMMER|DEPILADORA|"
        r"BALANZA DE BAÑO|PESO DIGITAL|BALANZA DE COCINA|MASAJEADOR|TENSIOMETRO|NEBULIZADOR)\b"
    )),

    # 10. Papelería y Oficina (útiles escolares, arte, oficina)
    ("Papelería y Oficina", re.compile(
        r"\b(ACUARELA|TEMPERA|PLASTILINA|CREYON|CRAYON|LAPIZ|LAPICES|BOLIGRAFO|MARCADOR|"
        r"RESALTADOR|BORRADOR|SACAPUNTAS|TIJERA ESCOLAR|REGLA|COMPAS|ESCUADRA|TRANSPORTADOR|"
        r"CUADERNO|LIBRETA|BLOCK DE DIBUJO|CARTULINA|HOJA BLANCA|RESMA|CARPETA|ARCHIVADOR|"
        r"ENGRAPADORA|GRAPA|CLIP|CHINCHETA|PERFORADORA|PEGA EN BARRA|SILICON LIQUIDO|"
        r"CINTA ADHESIVA|CORRECTOR|CALCULADORA|PIZARRA|BORRADOR DE PIZARRA|CARTUCHERA|"
        r"MORRAL ESCOLAR|PINCEL|LIENZO|PINTURA ACRILICA|FOAMI|PAPEL CREPE|PAPEL LUSTRE|"
        r"SELLADOR|ETIQUETA|POST-?IT|NOTAS ADHESIVAS|PORTALAPICES|BANDEJA DE ESCRITORIO)\b"
    )),

    # 11. Viaje y Recreación (maletas, bolsos, bicicletas, juguetes, camping, playa)
    ("Viaje y Recreación", re.compile(
        r"\b(MALETA|VALIJA|BOLSO DE VIAJE|BOLSO DE MANO|BOLSO DE PLAYA|BOLSO DEPORTIVO|"
        r"MORRAL|MOCHILA|NECESER|CARTERA|BILLETERA|"
        r"BICICLETA|PATINETA|MONOPATIN|PATINES|TRICICLO|CASCO P/BICICLETA|"
        r"JUGUETE|JUG\.|MUÑECA|PELOTA|BALON|RAQUETA|RACKETA|DOMINO|AJEDREZ|ROMPECABEZAS|"
        r"PISCINA|FLOTADOR|SALVAVIDAS|COLCHONETA|CARPA|CAMPING|SILLA DE PLAYA|SILLA CAMPING|"
        r"CAVA TERMICA|COOLER|SOMBRILLA DE PLAYA|PARAGUAS|PESCA|MANCUERNA|LENTES NADAR|YOGA)\b"
    )),

    # 12. Hogar y Decoración (muebles, lencería, decoración, iluminación decorativa, organización)
    ("Hogar y Decoración", re.compile(
        r"\b(SABANA|SABANAS|EDREDON|DUVET|COBIJA|FRAZADA|MANTA|COLCHA|CUBRECAMA|"
        r"ALMOHADA|ALMOHADON|COJIN|COJINES|FUNDA|TOALLA|TOALLAS|BATA DE BAÑO|"
        r"CORTINA|CORTINAS|BORLA|TUBO DE CORTINA|RIEL|ALFOMBRA|TAPETE|FELPUDO|"
        r"COLCHON|BOX SPRING|CAMA|LITERA|SOFA|MUEBLE|POLTRONA|BUTACA|SILLA|BANCO|TABURETE|"
        r"MESA|COMEDOR|ESCRITORIO|ESTANTE|REPISA|ARMARIO|CLOSET|GAVETERO|COMODA|ZAPATERA|"
        r"PERCHERO|GANCHO DE ROPA|CESTA|CANASTA|ORGANIZADOR|CAJA ORGANIZADORA|CARRITO DE BAR|"
        r"CUADRO|ESPEJO|RELOJ DE PARED|PORTARETRATO|FLORERO|JARRON|MACETA|PLANTA ARTIFICIAL|"
        r"ADORNO|FIGURA DECORATIVA|VELA|PORTAVELA|DIFUSOR|AROMATIZANTE|INCIENSO|"
        r"PANEL DE PARED 3D|LAMINA DE PIEDRA|PAPEL TAPIZ|VINIL DECORATIVO|"
        r"LAMPARA|PLAFON|APLIQUES?|ARBOL DE NAV|NAVIDAD|NAV\.|GUIRNALDA|ESFERA|"
        r"CAMINO DE MESA|MANTEL|INDIVIDUAL|TAPICERIA|BAÑO|DISPENSADOR DE JABON|JABONERA|"
        r"BASURERO|PAPELERA|CEPILLO DE BAÑO|ESCOBA|COLETO|TRAPEADOR|TOBO|BALDE|TENDEDERO)\b"
    )),
]

# Respaldo por sub-prefijo ERP (solo si ninguna regla semántica por descripción coincidió)
SUBPREFIX_FALLBACK = {
    "BOD": "Bodegón",
    "VID": "Video",
    "SON": "Audio",
    "CARBOC": "Audio",
    "CARRV": "Audio",
    "EMA": "Audio",
    "TELACC": "Tecnología",
    "TELTEL": "Telefonía",
    "TEL": "Tecnología",
    "COM": "Tecnología",
    "GAM": "Tecnología",
    "EMS": "Tecnología",
    "BLA": "Línea blanca",
    "COCMAQ": "Línea blanca",
    "COCREB": "Línea Menor",
    "COCMUE": "Hogar y Decoración",
    "COC": "Cocinas",
    "HOGOLL": "Línea Menor",
    "HOGSAR": "Línea Menor",
    "LENUTE": "Hogar y Decoración",
    "LENVAJ": "Hogar y Decoración",
    "LENVAS": "Hogar y Decoración",
    "NACAHO": "Hogar y Decoración",
    "FER": "Ferretería",
    "EMP": "Ferretería",
    "HOGHEE": "Ferretería",
    "HOGHID": "Ferretería",
    "HOGMIS": "Ferretería",
    "EMR": "Línea Menor",
    "HOG": "Línea Menor",
    "NACLIB": "Papelería y Oficina",
    "LENMAL": "Viaje y Recreación",
    "LENJAD": "Viaje y Recreación",
    "LEN": "Hogar y Decoración",
    "MUE": "Hogar y Decoración",
    "CON": "Hogar y Decoración",
    "ACT": "Hogar y Decoración",
    "NAC": "Hogar y Decoración",
    "CAR": "Ferretería",
}


def classify_product(codigo: str, descripcion: str) -> str:
    code = (codigo or "").strip().upper()
    desc = _norm_text(descripcion)

    # 1. Todos los artículos con prefijo BOD son Bodegón (alimentos, bebidas, licores, dulces)
    if code.startswith("BOD"):
        return "Bodegón"

    # 2. Reglas especiales de alta prioridad para evitar colisiones entre categorías
    if "ESPEJO" in desc and not any(k in desc for k in ("REFRIGERADOR", "NEVERA", "CONGELADOR", "MICROONDA", "HORNO")):
        return "Hogar y Decoración"

    if any(k in desc for k in ("ALFOMBRA", "LIMPION", "LIMPIADOR", "ORGANIZADOR", "GABINETE", "MUEBLE DE COCINA", "TIJERAS DE COCINA")):
        return "Hogar y Decoración"

    if "REBANADORA" in desc:
        return "Línea Menor"

    if (
        re.search(r"\b(HIELERAS?|CAVA\s+TERMICA|COOLER\s*/?\s*CAVA|HIELERA/CAVA)\b", desc)
        and "CAVA DE VINO" not in desc
        and "HIELERA ELECTRICA" not in desc
        and "SET PARA BAR" not in desc
    ):
        return "Hogar y Decoración"

    if code == "BLAFAHFRIG002" or "FABRICADOR DE HIELO FRIGILUX 10KG" in desc:
        return "Línea Menor"

    if code == "COCACCGAS014" or ("ADAPTADOR" in desc and ("WIFI" in desc or "WI-FI" in desc)):
        return "Tecnología"

    if "MAQUINA PARA HACER HIELO" in desc or "FABRICADOR DE HIELO" in desc or "MAQUINA DE HIELO" in desc:
        return "Línea blanca"

    if "LAVAMANOS" in desc:
        return "Hogar y Decoración"

    if "AIR FRIYER" in desc or "AIR FRYER" in desc or "FREIDORA DE AIRE" in desc:
        if "ALMOHADILLA" in desc or "MOLDE" in desc or "PAPEL" in desc:
            return "Hogar y Decoración"
        if not re.search(r"\b(?:60|90)\s*CM\b|EMPOTR", desc):
            return "Línea Menor"

    if "EXTRACTOR DE JUGO" in desc or "CAFETERA" in desc:
        return "Línea Menor"

    if "ESTACION DE BATERIA" in desc or "BATERRY PACK" in desc or "PLANTA ELECTRICA" in desc or "GENERADOR" in desc:
        return "Ferretería"

    if VOLTAGE_PROTECTOR_RE.search(desc):
        return "Ferretería"

    if "CARGADOR" in desc and any(k in desc for k in ("INGCO", "20V", "12V", "TALADRO", "P20S", "BATERIA DE AUTO", "ARRANCADOR")):
        return "Ferretería"

    if "BATERIA DE COCINA" in desc:
        return "Línea Menor"

    if "GRIFO" in desc or "GRIFERIA" in desc or "FREGADERO" in desc:
        if not code.startswith("ACTEXH"):
            return "Cocinas"

    if "CARRITO DE BAR" in desc or "CARRITO AUXILIAR" in desc or "CARRITO ORGANIZADOR" in desc:
        return "Hogar y Decoración"

    if (
        re.search(r"\b(MALETA|VALIJA)\b|\b(BOLSO|MORRAL|MOCHILA)\s+(?:PARA|P/)\s*LAPTOP\b", desc)
        and "HERRAMIENTA" not in desc
    ):
        return "Viaje y Recreación"

    if "LAMPARA" in desc or "BOMBILLO" in desc or "REFLECTOR" in desc:
        if "REFLECTOR" in desc or "BOMBILLO" in desc:
            return "Ferretería"
        return "Hogar y Decoración"

    if code.startswith("ACTEXH"):
        return "Hogar y Decoración"

    # 3. Evaluar reglas semánticas sobre la descripción
    for category, pattern in RULES:
        if pattern.search(desc):
            return category

    # 4. Respaldo por sub-prefijo ERP (6 chars primero, luego 3 chars)
    if len(code) >= 6 and code[:6] in SUBPREFIX_FALLBACK:
        return SUBPREFIX_FALLBACK[code[:6]]
    if len(code) >= 3 and code[:3] in SUBPREFIX_FALLBACK:
        return SUBPREFIX_FALLBACK[code[:3]]

    return "Hogar y Decoración"


# ==========================================================================
# Clasificador de Sublíneas / Subcategorías por Categoría Principal
# ==========================================================================

SUBCATEGORY_RULES = {
    "Línea blanca": [
        ("Aires Acondicionados", re.compile(r"\b(A/A|AIRE ACONDICIONADO|AIRE VENTANA|SPLIT|FAN COIL|PISO TECHO|CASSETTE|\d+\s*BTU)\b")),
        ("Vitrinas, Exhibidoras y Vineras", re.compile(r"\b(VITRINAS?|EXHIBIDOR\w*|VINERAS?|VINOTECAS?|CAVA DE VINO)\b")),
        ("Neveras y Refrigeradores", re.compile(r"\b(NEVERA\w*|REFRIGERADOR\w*|FRIGOBAR|MINIBAR)\b")),
        ("Congeladores y Enfriadores", re.compile(r"\b(CONGELADOR\w*|FREEZER|ENFRIADOR\w*)\b")),
        ("Lavadoras y Secadoras", re.compile(r"\b(LAVADORA\w*|SECADORA\w*|LAVASECADORA\w*|CENTRO DE LAVADO|LAVAVAJILLAS)\b")),
        ("Dispensadores y Hielo", re.compile(r"\b(DISPENSADOR\w*|DISP\.?\s+DE\s+AGUA|BEBEDERO|HIELO)\b")),
        ("Deshumidificadores", re.compile(r"\b(?:PRO-)?DESHUMI(?:DI)?FICADOR\w*\b")),
    ],
    "Video": [
        ("Televisores Smart TV", re.compile(r"\b(LED|QLED|OLED|UHD|TELEVISOR|SMART TV|GOOGLE TV|ANDROID TV)\b")),
        ("Bases y Soportes de TV", re.compile(r"\b(BASE|BASES|SOPORTE)\b")),
        ("Proyectores y Streaming", re.compile(r"\b(PROYECTOR|TV BOX|CHROMECAST|FIRE TV|ROKU|DECODIFICADOR|ANTENA|HDMI|CONTROL REMOTO)\b")),
    ],
    "Audio": [
        ("Audífonos y Auriculares", re.compile(r"\b(AUDIFONO|AUDIFONOS|AURICULAR|AIRPODS|EARBUDS|HEADSET|TWS)\b")),
        ("Barras de Sonido", re.compile(r"\b(BARRA DE SONIDO|SOUND\s*BAR|TEATRO EN CASA|HOME THEATER)\b")),
        ("Audio para Auto", re.compile(r"\b(PARA CARRO|PARA AUTO|P/ AUTO|DE AUTO|AMPLIFICADOR|SUBWOOFER|TWEETER|PIONEER)\b")),
        ("Radios", re.compile(r"\b(RADIO|RADIORRELOJ|MEGAFONO)\b")),
        ("Bocinas y Cornetas", re.compile(r"\b(BOCINA|BOCINAS|CORNETA|PARLANTE|ALTAVOZ|SPEAKER|EQUIPO)\b")),
    ],
    "Tecnología": [
        ("Cargadores y Tacos", re.compile(r"\b(CARGADOR|TACO|CUBO|MAGSAFE)\b")),
        ("Cables USB y Datos", re.compile(r"\b(CABLE)\b")),
        ("Cámaras de Seguridad", re.compile(r"\b(CAMARA|TAPO|EZVIZ|CCTV|DVR|NVR|WEBCAM)\b")),
        ("Redes y Wi-Fi", re.compile(r"\b(ROUTER|MODEM|REPETIDOR|EXTENSOR|SWITCH|ACCESS POINT|ADAPTADOR USB|ADAPTADOR (?:PARA SISTEMA )?WI-?FI|TARJETA DE RED)\b")),
        ("Monitores", re.compile(r"\bMONITOR(?:ES)?\b(?!\s+(?:CARDIACO|DE PRESION|DE BEBE|FETAL))")),
        ("Micrófonos", re.compile(r"\b(MICROFONOS?|LAVALIER)\b")),
        ("Laptops y Tablets", re.compile(r"\b(LAPTOP|NOTEBOOK|COMPUTADOR|ALL IN ONE|DESKTOP|MINI PC|TABLET|IPAD)\b")),
        ("Power Banks y Baterías", re.compile(r"\b(POWER BANK|POWERBANK|BATERIA|UPS)\b")),
        ("Estabilizadores y Soportes", re.compile(r"\b(ESTABILIZADOR|GIMBAL|TRIPODE|BASE DE CARRO|BASE DE MOTOCICLETA|SOPORTE|SELFIE|ARO DE LUZ)\b")),
        ("Smartwatches y Wearables", re.compile(r"\b(RELOJ INTELIGENTE|SMARTWATCH|SMART WATCH|APPLE WATCH|LENTES INTELIGENTES|AIRTAG)\b")),
        ("Impresoras y Escáneres", re.compile(r"\b(IMPRESORA|IMPRESORA MULTIFUNCIONAL|ESCANER|TINTA|CARTUCHO)\b")),
        ("Almacenamiento y Periféricos", re.compile(r"\b(MEMORIA|MICRO SD|PENDRIVE|FLASH|SSD|DISCO|TECLADO|MOUSE|RATON|HUB|GAMING|PLAYSTATION|XBOX|NINTENDO|CONSOLA)\b")),
        ("Forros y Accesorios", re.compile(r"\b(?:FORRO\w*|FUNDA\w*|CASE|ESTUCHE|VIDRIO|PROTECTOR|LLAVERO)\b")),
    ],
    "Telefonía": [
        ("Apple iPhone", re.compile(r"\b(IPHONE|APPLE)\b")),
        ("Samsung Galaxy", re.compile(r"\b(SAMSUNG|SAM |SAMS |GALAXY)\b")),
        ("Xiaomi Redmi", re.compile(r"\b(XIAOMI|REDMI|POCO)\b")),
        ("Honor", re.compile(r"\b(HONOR)\b")),
        ("Infinix", re.compile(r"\b(INFINIX)\b")),
        ("Motorola", re.compile(r"\b(MOTO |MOTOROLA)\b")),
        ("Tecno y Otros", re.compile(r"\b(TECNO|YEZZ|NOKIA|REALME|OPPO|ZTE|TCL)\b")),
    ],
    "Cocinas": [
        ("Campanas y Extractores", re.compile(r"\b(CAMPANA|EXTRACTOR|EXTRATOR)\b")),
        ("Fregaderos", re.compile(r"\b(FREGADEROS?|LAVA COPAS|ESCURRIDOR)\b")),
        ("Griferías de Cocina", re.compile(r"\b(GRIFOS?|GRIFERIA)\b")),
        ("Topes de Empotrar", re.compile(r"\b(TOPE)\b")),
        ("Hornos Empotrables", re.compile(r"^(HORNO\b|GAVETA CALENTADOR)")),
        ("Accesorios de Cocina", re.compile(r"^(ACCESORIOS?\b|PARRILLAS? PARA ESTUFA)")),
        ("Cocinas a Gas y Eléctricas", re.compile(r"\b(COCINA|ESTUFA)\b")),
    ],
    "Línea Menor": [
        ("Cuidado Personal", re.compile(r"\b(SECADOR|PLANCHA DE CABELLO|PLANCHA P/CABELLO|RIZADOR|CEPILLO SECADOR|CEPILLO ALISADOR|AFEITADORA|BARBERA|CORTADORA\w*|MAQUINA\s+DE\s+CORTAR\w*|RECORTADORA|TRIMMER|TREMMER|DEPILADORA|ESLTILIZADOR\w*|ESTILIZADOR\w*|MULTISTYLER|ESTERILIZADOR\w*|BALANZA|PESO|MASAJEADOR|TENSIOMETRO|NEBULIZADOR)\b")),
        ("Calentadores", re.compile(r"\b(CALENTADOR(?:ES)?\s+(?:DE\s+|D/\s*)?AGUA|CALENTADOR\s+AGUA|TERMOTANQUE|DUCHA\s+ELECTRICA)\b")),
        ("Extractores", re.compile(r"\bEXTRACTOR(?:ES)?\b")),
        ("Fabricadores de Hielo", re.compile(r"\b(FABRICADOR(?:A|ES)?\s+DE\s+HIELO|MAQUINA\s+(?:DE|PARA\s+HACER)\s+HIELO)\b")),
        ("Cafeteras y Teteras", re.compile(r"\b(CAFETERA|TETERA|HERVIDOR|ESPUMADOR|COLADOR)\b")),
        ("Moledoras", re.compile(r"\bMOLEDOR(?:A|AS|ES)?\b")),
        ("Rebanadoras", re.compile(r"\bREBANADORAS?\b")),
        ("Licuadoras y Batidoras", re.compile(r"\b(LICUADORA|LIC\.?\s+PERSONAL|BATIDORA|PROCESADOR|PICATODO|EXPRIMIDOR)\b")),
        ("Hornos Microondas", re.compile(r"\bMICROONDAS?\b")),
        ("Hornos de Mesa", re.compile(r"\b(HORNOS?|TOSTA\s*HORNOS?|PUERTA\s+FRANCESA)\b")),
        ("Freidoras", re.compile(r"\b(FREIDORAS?|AIR\s*FRI?YER)\b")),
        ("Sandwicheras, Tostadoras y Parrilleras", re.compile(r"\b(SANDWICHERAS?|WAFLERAS?|PRO-TOSTADORAS?|TOSTADORAS?|TOSTADOR\s+ELECTRICO|PARRILLERAS?|PARRILLAS?|ASADOR|CUP\s*CAKE\s+MAKER|COOKIE\s+MAKER|PANINI\s+MAKER|TOST[IY]\s*AREPAS?|MAQUINA\s+DE\s+DONUTS?|DONUT\s+MAKER)\b")),
        ("Planchas y Vaporizadores", re.compile(r"\b(PLANCHA DE VAPOR|PLANCHA SECA|PLANCHA DE ROPA|VAPORIZADOR|PLANCHA\b)")),
        ("Aspiradoras y Limpieza", re.compile(r"\b(ASPIRADORA|LIMPIADOR|MAQUINA DE COSER)\b")),
        ("Ventiladores y Climatización", re.compile(r"\b(VENTILADOR|ABANICO|CIRCULADOR|ENFRIADOR DE AIRE|HUMIDIFICADOR|DESHUMIDIFICADOR)\b")),
        ("Sartenes y Ollas Eléctricas", re.compile(r"\b(MULTIOLLAS?|MULTICOOKER|OLLA\s+(?:DE|A)\s+PRESION|OLLA\s+ELECTRICA|SARTEN(?:ES)?\s+ELECTRICO(?:S)?|OLLA\s+ARROCERA|ARROCERA)\b")),
        ("Ollas y Baterías", re.compile(r"\b(OLLA\b(?!\s+FREIDORA)|OLLAS|SARTEN(?:ES)?|CACEROLAS?|CALDERO|BATERIA DE COCINA|BUDARE|WOK)\b")),
    ],
    "Ferretería": [
        ("Protectores de Voltaje", VOLTAGE_PROTECTOR_RE),
        ("Herramientas Eléctricas", re.compile(r"\b(TALADRO|ROTOMARTILLO|ESMERIL|AMOLADORA|SIERRA|CALADORA|LIJADORA|DESTORNILLADOR INALAMBRICO|ATORNILLADOR|LLAVE DE IMPACTO|SOLDADOR|CAUTIN|PISTOLA DE CALOR|PISTOLA DE PINTAR|MOTOSIERRA|DESMALEZADORA|SOPLADORA|PLANTA ELECTRICA|GENERADOR|ESTACION DE BATERIA|BATERRY PACK)\b")),
        ("Hidrojets y Compresores", re.compile(r"\b(HIDROJET|HIDROLAVADORA|COMPRESOR|BOMBA|BOMPA|MOTOBOMBA)\b")),
        ("Electricidad y Regletas", re.compile(r"\b(REGLETA|EXTENSION|TOMACORRIENTE|INTERRUPTOR|BREAKER|BOMBILLO|REFLECTOR|CINTA AISLANTE)\b")),
        ("Baterías y Pilas", re.compile(r"\b(BATERIA|BATERIAS|PILAS|CARGADOR DE BATERIA)\b")),
        ("Lubricantes y Automotriz", re.compile(r"\b(ADITIVO|LUBRICANTE|ACEITE|REFRIGERANTE|LIGA DE FRENO|LIMPIA INYECTOR|GATO HIDRAULICO)\b")),
        ("Seguridad y Cajas Fuertes", re.compile(r"\b(CAJA FUERTE|CAJA D/SEGURIDAD|CANDADO|CERRADURA)\b")),
        ("Herramientas Manuales", re.compile(r"\b(ALICATE|DESTORNILLADOR|MARTILLO|LLAVE|DADOS|RACHET|BROCA|DISCO|SERRUCHO|NIVEL|CINTA METRICA|ESPATULA|CEPILLO|BOLSO DE HERRAMIENTAS|CAJA DE HERRAMIENTAS|PINZA|ESCALERA)\b")),
    ],
    "Bodegón": [
        ("Licores y Destilados", re.compile(r"\b(RON|WHISKY|WHISKEY|VODKA|GINEBRA|GIN|TEQUILA|LICOR|ANIS|BRANDY|COGNAC|AGUARDIENTE|SANTA TERESA|CACIQUE|PAMPERO|DIPLOMATICO|BUCHANAN|OLD PARR|JOHNNIE|CHIVAS|GORDONS|SMIRNOFF|ABSOLUT)\b")),
        ("Vinos y Espumantes", re.compile(r"\b(VINO|CHAMPAGNE|ESPUMANTE|PROSECCO|SANGRIA|LAMBRUSCO|MERLOT|CABERNET|CHARDONNAY|SAUVIGNON)\b")),
        ("Cervezas", re.compile(r"\b(CERVEZA|CORONITA|CORONA|ZULIA|POLAR|SOLERA|HEINEKEN|STELLA|BUDWEISER|MODELO)\b")),
        ("Refrescos, Jugos y Aguas", re.compile(r"\b(REFRESCO|GASEOSA|COCA COLA|PEPSI|MALTA|JUGO|NECTAR|YUKERY|AGUA|GATORADE|POWERADE|RED BULL|MONSTER|TE |NESTEA|LIPTON|FRUGY|ENERG)\b")),
        ("Helados y Lácteos", re.compile(r"\b(HELADO|PALETA|BARQUILLA|TINA|YOGURT|LECHE|QUESO|MANTEQUILLA)\b")),
        ("Chocolates y Dulces", re.compile(r"\b(CHOCOLATE|CARAMELO|CHICLE|GOMITA|CHUPETA|BOMBOM|PIRULIN|NUTELLA|CREMA DE AVELLANA|DULCE|MENTA|SAVOY|TORONTO|SAMBA|CRICRI|SNICKERS|M&M|FERRERO|KINDER|TRUFAS)\b")),
        ("Snacks y Galletas", re.compile(r"\b(GALLETA|DORITOS|PRINGLES|PEPITO|CHEETOS|RUFFLES|TOSTITOS|PAPAS|SNACK|MANI|PISTACHO|ALMENDRA|COTUFA|PALOMITA|BELVITA|OREO|CLUB SOCIAL|TARTALETA|PLANTILLA|CEREAL|FLAKES)\b")),
    ],
    "Hogar y Decoración": [
        ("Cavas y Hieleras", re.compile(r"(?<!C/)\b(HIELERAS?|CAVA\s+TERMICA|COOLER\s*/?\s*CAVA|HIELERA/CAVA)\b")),
        ("Ropa de Cama y Sábanas", re.compile(r"\b(SABANA|SABANAS|EDREDON|DUVET|COBIJA|FRAZADA|MANTA|COLCHA|CUBRECAMA|FORRO P/CAMA|FORRO DUVET)\b")),
        ("Almohadas y Cojines", re.compile(r"\b(ALMOHADA|ALMOHADON|COJIN|COJINES|FUNDA)\b")),
        ("Toallas y Baño", re.compile(r"\b(TOALLA|TOALLAS|BATA DE BAÑO|CORTINA D/BAÑO|P/BAÑO|BAÑO|JABON|LAVAMANOS|CEPILLO DE BAÑO)\b")),
        ("Cortinas y Alfombras", re.compile(r"\b(CORTINA|CORTINAS|BORLA|RIEL|ALFOMBRA|TAPETE|FELPUDO)\b")),
        ("Muebles de Sala", re.compile(r"\b(MUEBLE\s*(DE\s*|P/?\s*|PARA\s*)?TV|CENTRO\s+DE\s+ENTRETENIMIENTO|SOFAS?|SILLON(ES)?|POLTRONAS?|BUTACAS?|SILLAS?|ESTANTES?|FORRO\s+DE\s+SOFA)\b")),
        ("Muebles de Habitación", re.compile(r"(?!.*\b(PROTECTOR\s+(DE|PARA)\s+CAMA|FORRO\s+P/?CAMA|ROPA\s+DE\s+CAMA)\b).*\b(GAVETEROS?|COMODAS?|BANCOS?|CAMAS?|LITERAS?|BOX\s+SPRING|NOCHEROS?|MESAS?\s+DE\s+NOCHE)\b")),
        ("Muebles y Sillas", re.compile(r"\b(TABURETE|MUEBLE|MESA|COMEDOR|ESCRITORIO|ARMARIO|CLOSET|GABINETE|REPISA|CARRITO)\b")),
        ("Colchones y Camas", re.compile(r"\b(COLCHON|BOX SPRING|CAMA|LITERA)\b")),
        ("Mesa, Vajilla y Utensilios", re.compile(r"\b(VAJILLA|PLATO|BOWL|TAZA|VASO|COPA|JARRA|TERMO|BOTELLA|LONCHERA|PORTACOMIDA|ENVASE|CONTENEDOR|CUBIERTO|TENEDOR|CUCHARA|CUCHILLO|AFILADOR|ABRELATAS|ABLANDADOR|PELADOR|RALLADOR|ESPATULA|TABLA DE PICAR|FRUTERO|ACEITERA|SALERO|AZUCARERA|CAMINO DE MESA|MANTEL|INDIVIDUAL|LIMPION|PAÑOS P/COCINA|SERVILLETERO|PANERA|TIJERAS)\b")),
        ("Decoración y Cuadros", re.compile(r"\b(CUADRO|ESPEJO|RELOJ DE PARED|PORTARETRATO|FLORERO|JARRON|MACETA|PLANTA|FLORAL|ADORNO|FIGURA|VELA|PORTAVELA|DIFUSOR|AROMATIZANTE|INCIENSO)\b")),
        ("Iluminación y Lámparas", re.compile(r"\b(LAMPARA|PLAFON|APLIQUE|LUZ )\b")),
        ("Organización y Limpieza", re.compile(r"\b(ORGANIZADOR|CESTA|CANASTA|CAJA ORGANIZADORA|ZAPATERA|PERCHERO|GANCHO|BASURERO|PAPELERA|ESCOBA|COLETO|TRAPEADOR|TOBO|BALDE|TENDEDERO|FORRO.*GAVETA)\b")),
        ("Paneles 3D y Paredes", re.compile(r"\b(PANEL DE PARED|LAMINA DE PIEDRA|PAPEL TAPIZ|VINIL)\b")),
        ("Navidad y Temporada", re.compile(r"\b(NAVIDAD|NAV\.|ARBOL DE NAV|GUIRNALDA|ESFERA)\b")),
    ],
    "Papelería y Oficina": [
        ("Escritura y Marcadores", re.compile(r"\b(BOLIGRAFO|LAPIZ|LAPICES|MARCADOR|RESALTADOR|CORRECTOR|BORRADOR|SACAPUNTAS)\b")),
        ("Arte, Pintura y Dibujo", re.compile(r"\b(ACUARELA|TEMPERA|PLASTILINA|CREYON|CRAYON|PINCEL|LIENZO|PINTURA|FOAMI|BLOCK DE DIBUJO|CARTULINA|PAPEL CREPE|PAPEL LUSTRE)\b")),
        ("Cuadernos y Papel", re.compile(r"\b(CUADERNO|LIBRETA|HOJA|RESMA|POST-?IT|NOTAS|ETIQUETA)\b")),
        ("Archivo y Oficina", re.compile(r"\b(CARPETA|ARCHIVADOR|ENGRAPADORA|GRAPA|CLIP|GANCHO|CHINCHETA|PERFORADORA|CALCULADORA|PIZARRA|REGLA|COMPAS|ESCUADRA|TRANSPORTADOR|TIJERA)\b")),
        ("Adhesivos y Manualidades", re.compile(r"\b(PEGA|SILICON|CINTA ADHESIVA|ALMOHADILLA DOBLE FAZ|SELLADOR)\b")),
    ],
    "Viaje y Recreación": [
        ("Maletas y Bolsos", re.compile(r"\b(MALETA|VALIJA|BOLSO|MORRAL|MOCHILA|NECESER|CARTERA|BILLETERA)\b")),
        ("Bicicletas y Movilidad", re.compile(r"\b(BICICLETA|PATINETA|MONOPATIN|PATINES|TRICICLO|CASCO)\b")),
        ("Playa, Piscina y Camping", re.compile(r"\b(PISCINA|FLOTADOR|SALVAVIDAS|COLCHONETA|CARPA|CAMPING|PLAYA|COOLER|CAVA TERMICA|SOMBRILLA|PARAGUAS|LENTES NADAR)\b")),
        ("Juguetes y Deportes", re.compile(r"\b(JUGUETE|JUG\.|MUÑECA|PELOTA|BALON|RAQUETA|RACKETA|DOMINO|AJEDREZ|ROMPECABEZAS|MANCUERNA|YOGA|PESCA)\b")),
    ],
}

SUBCATEGORY_DEFAULTS = {
    "Línea blanca": "Otros Línea blanca",
    "Video": "Accesorios de Video",
    "Audio": "Bocinas y Cornetas",
    "Tecnología": "Otros Tecnología",
    "Telefonía": "Otros Teléfonos",
    "Cocinas": "Accesorios de Cocina",
    "Línea Menor": "Otros Electrodomésticos",
    "Ferretería": "Otros Ferretería",
    "Bodegón": "Despensa y Otros",
    "Hogar y Decoración": "Decoración y Otros",
    "Papelería y Oficina": "Otros Papelería",
    "Viaje y Recreación": "Otros Recreación",
}


def classify_subcategory(category: str, codigo: str, descripcion: str) -> str:
    desc = _norm_text(descripcion)
    rules = SUBCATEGORY_RULES.get(category, [])
    for sub_name, pattern in rules:
        if pattern.search(desc):
            return sub_name
    return SUBCATEGORY_DEFAULTS.get(category, "General")

