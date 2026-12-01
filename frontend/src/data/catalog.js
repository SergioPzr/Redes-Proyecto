export const SERVICIOS_CATALOGO = [
  {
    id: "aceite",
    nombre: "Cambio de aceite sintético + filtro + revisión visual",
    precio: "S/ 160 – S/ 250",
    guia: "AM-MNT-001",
    duracion: "45 min",
    detalle:
      "Aceite sintético según especificación OEM (0W-20, 5W-20 o 5W-30), filtro nuevo y revisión de niveles (cada 5,000 km o 6 meses en Lima).",
  },
  {
    id: "pastillas",
    nombre: "Cambio de pastillas de freno (eje delantero)",
    precio: "S/ 100 – S/ 320",
    guia: "AM-SIS-001",
    duracion: "60 – 90 min",
    detalle:
      "Sustitución al alcanzar 3 mm de espesor remanente. Opciones estándar (S/ 100–200) o semiprofesional (S/ 180–320); rectificado de discos adicional S/ 40–80 c/u.",
  },
  {
    id: "liquido-frenos",
    nombre: "Cambio completo de líquido de frenos (DOT 3 / DOT 4)",
    precio: "S/ 60 – S/ 100",
    guia: "AM-SIS-001",
    duracion: "40 min",
    detalle:
      "Purga completa del sistema hidráulico cada 2 años o 40,000 km. Nunca usamos DOT 5 silicona para proteger sellos y moduladores ABS.",
  },
  {
    id: "alineamiento",
    nombre: "Alineamiento computarizado + balanceo (4 ruedas)",
    precio: "S/ 80 – S/ 130",
    guia: "AM-SIS-001",
    duracion: "60 min",
    detalle:
      "Incluye revisión previa de suspensión, rótulas, terminales y calibración de presión en frío según etiqueta de puerta.",
  },
  {
    id: "diagnostico-obd",
    nombre: "Diagnóstico electrónico (escáner OBD-II + informe)",
    precio: "S/ 30 – S/ 60",
    guia: "AM-DGN-001",
    duracion: "30 – 45 min",
    detalle:
      "Lectura real de códigos de falla (Check Engine, ABS, Airbag), interpretación técnica y orientación para aprobar la Revisión Técnica (CITV).",
  },
  {
    id: "afinamiento",
    nombre: "Afinamiento básico (bujías convencionales + filtros)",
    precio: "S/ 200 – S/ 350",
    guia: "AM-MNT-001",
    duracion: "90 min",
    detalle:
      "Reemplazo de filtro de aire, filtro de cabina, bujías e inspección del cuerpo de aceleración. Bujías de iridio se cotizan según modelo exacto.",
  },
  {
    id: "transmision-cvt",
    nombre: "Cambio de fluido de caja automática / CVT / IVT",
    precio: "S/ 220 – S/ 400",
    guia: "AM-MNT-001",
    duracion: "90 min",
    detalle:
      "Uso exclusivo de fluido OEM exacto por modelo (Toyota CVT Fluid FE, ATF SP-IV, Kia SP-CVT1 o Nissan CVT) cada 40,000 – 60,000 km.",
  },
  {
    id: "garantia-presupuesto",
    nombre: "Inspección Pre-CITV y evaluación de batería",
    precio: "S/ 50 – S/ 120",
    guia: "AM-ATC-001",
    duracion: "45 min",
    detalle:
      "Verificación de luces, gases, suspensión, frenos y carga de batería/alternador. Todo servicio cuenta con garantía de 30 días o 1,000 km en mano de obra.",
  },
];

export const MANUALES_TECNICOS = [
  {
    codigo: "AM-MNT-001",
    titulo: "Guía Técnica N.° 1 — Mantenimiento Preventivo por Modelo",
    version: "v2.0 · 14 págs.",
    archivo: "AM-MNT-001_Guia_Mantenimiento_Preventivo.pdf",
    resumen:
      "Fichas técnicas para Toyota Corolla, Hyundai Accent, Nissan Versa y Kia Rio/Soluto, intervalos de servicio severo en Lima (5,000 km) y plan hasta 100,000 km.",
    preguntasEjemplo: [
      "¿Qué aceite usa el Toyota Corolla 1.8?",
      "¿Cada cuántos kilómetros se cambia el fluido CVT en Lima?",
    ],
  },
  {
    codigo: "AM-SEG-001",
    titulo: "Guía Técnica N.° 2 — Seguridad y Precauciones en el Taller",
    version: "v2.0 · 12 págs.",
    archivo: "AM-SEG-001_Guia_Seguridad_Taller.pdf",
    resumen:
      "Normas SST en zona de elevadores, uso obligatorio de EPP, bloqueo de energía, manipulación segura de fluidos calientes y protocolos de emergencia.",
    preguntasEjemplo: [
      "¿Puedo ingresar a la zona de elevadores sin acompañante?",
      "¿Qué precauciones hay con el radiador en caliente?",
    ],
  },
  {
    codigo: "AM-ATC-001",
    titulo: "Guía Técnica N.° 3 — Preguntas Frecuentes, Precios y Garantía",
    version: "v1.0 · 9 págs.",
    archivo: "AM-ATC-001_Guia_Preguntas_Frecuentes_Precios_Garantia.pdf",
    resumen:
      "Horarios de atención en Ate, medios de pago (Yape, Plin, tarjetas), tarifario referencial Lima 2026, repuestos propios, garantía y Libro de Reclamaciones.",
    preguntasEjemplo: [
      "¿Cuál es el horario de atención y dirección del taller?",
      "¿Qué cubre la garantía del taller?",
    ],
  },
  {
    codigo: "AM-DGN-001",
    titulo: "Guía Técnica N.° 4 — Testigos del Tablero, Diagnóstico y CITV",
    version: "v1.0 · 8 págs.",
    archivo: "AM-DGN-001_Guia_Tablero_Diagnostico_CITV.pdf",
    resumen:
      "Código de colores ISO 2575 (rojo, ámbar, verde/azul), qué hacer si parpadea Check Engine o enciende testigo de aceite, y checklist para aprobar el CITV.",
    preguntasEjemplo: [
      "¿Qué significa si parpadea el testigo Check Engine?",
      "¿Qué revisan en la inspección técnica CITV?",
    ],
  },
  {
    codigo: "AM-SIS-001",
    titulo: "Guía Técnica N.° 5 — Frenos, Neumáticos y Batería",
    version: "v1.0 · 7 págs.",
    archivo: "AM-SIS-001_Guia_Frenos_Neumaticos_Bateria.pdf",
    resumen:
      "Espesor mínimo de pastillas (3 mm), profundidad legal MTC de llantas (1,6 mm vs 3 mm recomendado), código DOT de edad y vida útil de batería en Lima.",
    preguntasEjemplo: [
      "¿Con cuántos milímetros se cambian las pastillas de freno?",
      "¿Cómo leer el código DOT de fabricación de un neumático?",
    ],
  },
];
