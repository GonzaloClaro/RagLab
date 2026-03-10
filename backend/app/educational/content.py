"""
Contenido educativo para el RAG Learning Lab.

Este modulo contiene todo el material didactico estructurado por etapa
del pipeline RAG. El contenido se consume desde la UI para ensenar
a los usuarios como funciona cada fase del proceso.
"""

from typing import Optional


_CONTENT: dict[str, dict] = {
    # ------------------------------------------------------------------
    # EXTRACTION
    # ------------------------------------------------------------------
    "extraction": {
        "stage": "extraction",
        "title": "Extraccion de Texto",
        "description": (
            "La extraccion de texto es el primer paso del pipeline RAG: "
            "convertir documentos en distintos formatos (PDF, DOCX, HTML, TXT) "
            "a texto plano utilizable. La calidad de esta etapa determina el "
            "techo de calidad de todo el sistema, porque ningun paso posterior "
            "puede recuperar informacion que se perdio aqui."
        ),
        "key_concepts": [
            {
                "title": "Formatos de origen",
                "explanation": (
                    "Cada formato tiene sus propios retos. Los PDF pueden contener "
                    "texto como imagen (requieren OCR), los DOCX tienen estructura "
                    "XML interna, y el HTML mezcla contenido con marcado. Entender "
                    "el formato de origen es clave para elegir la estrategia de "
                    "extraccion correcta."
                ),
            },
            {
                "title": "Extraccion limpia vs. extraccion cruda",
                "explanation": (
                    "La extraccion cruda (raw) vuelca todo el contenido tal cual, "
                    "incluyendo encabezados, pies de pagina, numeros de pagina y "
                    "artefactos. La extraccion limpia aplica heuristicas para "
                    "eliminar ruido, pero corre el riesgo de descartar contenido "
                    "relevante. El balance entre ambas depende del tipo de documento."
                ),
            },
            {
                "title": "Preservacion de estructura",
                "explanation": (
                    "Algunos documentos tienen estructura significativa: titulos, "
                    "listas, tablas. Preservar esa estructura facilita etapas "
                    "posteriores como el chunking por encabezados. Perderla obliga "
                    "a usar estrategias de segmentacion menos precisas."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Extraccion cruda (raw)",
                "pros": [
                    "No se pierde ningun contenido del documento original",
                    "Proceso simple y reproducible",
                    "Util como linea base para comparar",
                ],
                "cons": [
                    "Incluye ruido: encabezados repetidos, pies de pagina, numeracion",
                    "Puede contener caracteres ilegibles o artefactos de formato",
                    "Parrafos pueden aparecer mezclados o en orden incorrecto",
                ],
            },
            {
                "option": "Extraccion limpia (cleaned)",
                "pros": [
                    "Texto mas legible y listo para procesar",
                    "Menos ruido mejora la calidad del chunking y la busqueda",
                    "Reduce el tamano del texto, ahorrando tokens",
                ],
                "cons": [
                    "Riesgo de eliminar contenido relevante por error",
                    "Las heuristicas de limpieza pueden no funcionar con todos los documentos",
                    "Requiere calibracion segun el tipo de documento",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar extraccion cruda vs. limpia",
                "description": (
                    "Sube un mismo documento y observa la diferencia entre el "
                    "texto crudo y el texto limpio. Busca contenido que se haya "
                    "perdido o ruido que se haya eliminado correctamente."
                ),
                "steps": [
                    "Sube un documento PDF con encabezados y pies de pagina",
                    "Observa el texto extraido en modo crudo",
                    "Activa la limpieza y compara el resultado",
                    "Verifica que no se haya perdido contenido importante",
                ],
            },
            {
                "title": "Probar con y sin eliminacion de encabezados",
                "description": (
                    "Los encabezados repetidos en cada pagina contaminan los "
                    "chunks. Prueba a eliminarlos y observa como mejora la "
                    "coherencia del texto resultante."
                ),
                "steps": [
                    "Sube un documento con encabezado repetido en cada pagina",
                    "Extrae sin eliminar encabezados y revisa los chunks generados",
                    "Activa la eliminacion de encabezados y compara",
                    "Nota como cambia la calidad de los chunks",
                ],
            },
        ],
        "what_to_observe": [
            "Contenido faltante: parrafos o secciones que desaparecieron durante la extraccion",
            "Texto ilegible: caracteres extranios, codificacion rota o simbolos sin sentido",
            "Parrafos fusionados: dos parrafos distintos que aparecen como uno solo",
            "Ruido residual: numeros de pagina, encabezados repetidos, notas al pie duplicadas",
            "Orden del contenido: si el texto respeta el flujo logico del documento original",
        ],
    },
    # ------------------------------------------------------------------
    # PREPROCESSING
    # ------------------------------------------------------------------
    "preprocessing": {
        "stage": "preprocessing",
        "title": "Preprocesamiento de Texto",
        "description": (
            "El preprocesamiento transforma el texto extraido para mejorar la "
            "calidad de la recuperacion. Incluye operaciones como normalizar "
            "mayusculas, eliminar caracteres especiales y segmentar secciones. "
            "Cada transformacion implica un compromiso entre uniformidad y "
            "preservacion de informacion."
        ),
        "key_concepts": [
            {
                "title": "Por que importa el preprocesamiento",
                "explanation": (
                    "Un buen preprocesamiento mejora la calidad de las busquedas "
                    "porque reduce la variabilidad superficial del texto. Si 'RAG' "
                    "y 'rag' se tratan como palabras distintas, el sistema puede "
                    "perder resultados relevantes. Pero normalizar demasiado puede "
                    "eliminar informacion util."
                ),
            },
            {
                "title": "Normalizacion de texto",
                "explanation": (
                    "Incluye convertir a minusculas, eliminar acentos, expandir "
                    "abreviaciones y unificar formatos de fecha. Cada operacion "
                    "reduce la variedad del texto a costa de perder matices."
                ),
            },
            {
                "title": "Segmentacion por secciones",
                "explanation": (
                    "Dividir el documento en secciones logicas antes del chunking "
                    "permite que cada chunk pertenezca a una seccion coherente. "
                    "Esto es especialmente util en documentos largos con estructura "
                    "clara como manuales o informes."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Convertir a minusculas",
                "pros": [
                    "Mejora el matching: 'Python' y 'python' se tratan igual",
                    "Reduce la dimensionalidad del vocabulario",
                    "Simple de implementar y reversible conceptualmente",
                ],
                "cons": [
                    "Se pierden nombres propios: 'Apple' (empresa) vs 'apple' (fruta)",
                    "Acronimos pierden significado: 'NASA' se convierte en 'nasa'",
                    "En algunos idiomas, las mayusculas son semanticamente importantes",
                ],
            },
            {
                "option": "Eliminar caracteres especiales",
                "pros": [
                    "Reduce ruido en el texto",
                    "Evita problemas de tokenizacion",
                    "Mejora la consistencia del embedding",
                ],
                "cons": [
                    "Se pierden formulas matematicas y codigo fuente",
                    "Simbolos como '@', '#' y '$' pueden ser semanticamente relevantes",
                    "URLs y emails quedan inutilizables",
                ],
            },
            {
                "option": "Eliminar stopwords",
                "pros": [
                    "Reduce el tamano del texto",
                    "Puede mejorar precision en busqueda por keywords",
                ],
                "cons": [
                    "Modelos modernos de embeddings ya manejan stopwords",
                    "Frases como 'to be or not to be' pierden sentido completamente",
                    "Puede afectar negativamente a embeddings contextuales",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar con y sin minusculas",
                "description": (
                    "Procesa el mismo texto con y sin conversion a minusculas. "
                    "Busca un termino que aparezca en ambas formas y compara "
                    "los resultados de recuperacion."
                ),
                "steps": [
                    "Sube un documento que contenga nombres propios y acronimos",
                    "Procesa con conversion a minusculas activada",
                    "Procesa sin conversion y compara los chunks resultantes",
                    "Realiza una busqueda con un nombre propio y observa las diferencias",
                ],
            },
            {
                "title": "Probar segmentacion por secciones",
                "description": (
                    "Usa un documento con estructura clara (titulos, subtitulos) "
                    "y compara el resultado de segmentar por secciones vs. no hacerlo."
                ),
                "steps": [
                    "Sube un documento con secciones bien definidas",
                    "Procesa sin segmentacion y observa los chunks",
                    "Activa la segmentacion por secciones",
                    "Compara si los chunks respetan los limites logicos del documento",
                ],
            },
        ],
        "what_to_observe": [
            "Perdida de informacion: nombres propios, acronimos o datos que desaparecen",
            "Preservacion estructural: si las secciones y parrafos mantienen su coherencia",
            "Impacto en la busqueda: si los resultados mejoran o empeoran tras el preprocesamiento",
            "Tamano del texto: cuanto se reduce el volumen y si la reduccion es deseable",
        ],
    },
    # ------------------------------------------------------------------
    # CHUNKING  (seccion mas extensa por su importancia)
    # ------------------------------------------------------------------
    "chunking": {
        "stage": "chunking",
        "title": "Chunking: Segmentacion del Texto",
        "description": (
            "El chunking es posiblemente la etapa mas critica del pipeline RAG. "
            "Consiste en dividir el texto en fragmentos (chunks) que seran "
            "indexados y recuperados individualmente. El tamano, la estrategia "
            "y el solapamiento de los chunks determinan directamente la calidad "
            "de las respuestas generadas: chunks demasiado pequenos pierden "
            "contexto, chunks demasiado grandes diluyen la informacion relevante."
        ),
        "key_concepts": [
            {
                "title": "Que es el chunking y por que importa",
                "explanation": (
                    "Cuando un usuario hace una pregunta, el sistema RAG no busca "
                    "en el documento completo: busca en los chunks individuales. "
                    "Si la respuesta esta dividida entre dos chunks sin solapamiento, "
                    "el sistema puede no encontrarla. Si un chunk es demasiado largo, "
                    "la respuesta queda diluida entre informacion irrelevante. El "
                    "chunking define las 'unidades de conocimiento' del sistema."
                ),
            },
            {
                "title": "El compromiso del tamano de chunk",
                "explanation": (
                    "Chunks pequenos (100-200 tokens) son mas precisos pero pierden "
                    "contexto. Chunks grandes (800-1500 tokens) preservan contexto "
                    "pero pueden mezclar temas distintos y diluir la relevancia. "
                    "No existe un tamano universalmente optimo: depende del tipo de "
                    "documento, del tipo de preguntas esperadas y del modelo de "
                    "embedding utilizado."
                ),
            },
            {
                "title": "Solapamiento (overlap)",
                "explanation": (
                    "El overlap es la cantidad de texto compartida entre chunks "
                    "consecutivos. Existe para resolver un problema fundamental: "
                    "cuando una idea importante cae justo en el limite entre dos "
                    "chunks, sin overlap esa idea queda cortada y ninguno de los "
                    "dos chunks la contiene completa. Un overlap del 10-20%% del "
                    "tamano del chunk suele ser un buen punto de partida. "
                    "Demasiado overlap genera redundancia e incrementa el indice; "
                    "muy poco overlap arriesga perder informacion en los bordes."
                ),
            },
            {
                "title": "Estrategias de chunking",
                "explanation": (
                    "Existen multiples estrategias, cada una optimizada para "
                    "distintos tipos de contenido. La eleccion de la estrategia "
                    "es tan importante como el tamano del chunk. Un documento "
                    "tecnico con secciones claras se beneficia del chunking por "
                    "encabezados; un texto narrativo fluido puede funcionar mejor "
                    "con chunking por parrafos o semantico."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Chunking de tamano fijo (fixed_size)",
                "pros": [
                    "Simple y predecible: cada chunk tiene el mismo tamano",
                    "Facil de implementar y depurar",
                    "Funciona razonablemente bien como linea base",
                    "Control preciso sobre el numero de tokens por chunk",
                ],
                "cons": [
                    "Corta oraciones y parrafos a la mitad sin respetar limites naturales",
                    "Un chunk puede empezar a mitad de una idea y terminar a mitad de otra",
                    "No aprovecha la estructura del documento",
                    "Puede separar una pregunta de su respuesta en un FAQ",
                ],
            },
            {
                "option": "Chunking por parrafos (paragraph)",
                "pros": [
                    "Respeta limites naturales del texto",
                    "Cada chunk tiende a contener una idea completa",
                    "No requiere informacion estructural adicional",
                    "Buena opcion por defecto para texto narrativo",
                ],
                "cons": [
                    "El tamano de los chunks es variable e impredecible",
                    "Parrafos muy cortos generan chunks con poco contexto",
                    "Parrafos muy largos pueden exceder el limite del embedding",
                    "No funciona bien con texto que no tiene parrafos claros",
                ],
            },
            {
                "option": "Chunking por encabezados (heading)",
                "pros": [
                    "Aprovecha la estructura logica del documento",
                    "Cada chunk corresponde a una seccion tematica coherente",
                    "Facilita la asignacion de metadata (titulo de seccion)",
                    "Ideal para documentos tecnicos, manuales y reportes",
                ],
                "cons": [
                    "Requiere que el documento tenga encabezados bien definidos",
                    "Secciones muy largas generan chunks enormes que necesitan sub-division",
                    "Secciones muy cortas generan chunks con poco contexto",
                    "No funciona con documentos sin estructura de encabezados",
                ],
            },
            {
                "option": "Chunking semantico (semantic)",
                "pros": [
                    "Agrupa contenido por similitud tematica real",
                    "Detecta cambios de tema automaticamente",
                    "Produce chunks con alta coherencia interna",
                    "No depende de la estructura superficial del documento",
                ],
                "cons": [
                    "Computacionalmente costoso: requiere calcular embeddings para cada oracion",
                    "Menos predecible: los limites dependen del modelo de embedding",
                    "Puede ser dificil de depurar cuando produce resultados inesperados",
                    "El umbral de similitud para dividir requiere calibracion",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar chunk_size 200 vs 800",
                "description": (
                    "Cambia el tamano de chunk y observa como afecta la cantidad "
                    "de chunks generados, su contenido y la calidad de la "
                    "recuperacion. Este es el experimento mas revelador para "
                    "entender el impacto del tamano."
                ),
                "steps": [
                    "Configura chunk_size en 200 y procesa tu documento",
                    "Anota cuantos chunks se generaron y revisa su contenido",
                    "Cambia chunk_size a 800 y reprocesa el mismo documento",
                    "Compara: cuantos chunks hay ahora? Los chunks son mas coherentes?",
                    "Haz la misma pregunta con ambas configuraciones y compara los resultados",
                ],
            },
            {
                "title": "Probar overlap 0 vs overlap significativo",
                "description": (
                    "Eliminar el overlap revela el problema de la informacion "
                    "cortada en los bordes. Este experimento te ayudara a "
                    "entender por que el overlap existe."
                ),
                "steps": [
                    "Configura overlap en 0 y chunk_size en 300",
                    "Busca una idea que sepas que esta en el documento",
                    "Si no la encuentras, revisa los bordes de los chunks: esta cortada?",
                    "Ahora configura overlap en 50 y reprocesa",
                    "Repite la busqueda y observa si ahora la encuentra",
                ],
            },
            {
                "title": "Chunking por parrafos vs por encabezados",
                "description": (
                    "Usa un documento con estructura clara (titulos y subtitulos) "
                    "y compara como cada estrategia divide el contenido."
                ),
                "steps": [
                    "Sube un documento con secciones y subsecciones claras",
                    "Aplica chunking por parrafos y revisa los chunks",
                    "Aplica chunking por encabezados al mismo documento",
                    "Compara: los chunks por encabezados respetan mejor las secciones tematicas?",
                    "Haz una pregunta especifica sobre una seccion y compara que estrategia la recupera mejor",
                ],
            },
            {
                "title": "Probar chunking semantico",
                "description": (
                    "El chunking semantico detecta cambios de tema automaticamente. "
                    "Compara los limites que elige el modelo con los limites "
                    "naturales que tu identificarias como lector."
                ),
                "steps": [
                    "Sube un documento que mezcle varios temas en un texto continuo",
                    "Aplica chunking semantico",
                    "Revisa los chunks: coinciden los limites con los cambios de tema reales?",
                    "Compara con chunking de tamano fijo sobre el mismo texto",
                    "Observa si el chunking semantico produce chunks mas coherentes tematicamente",
                ],
            },
        ],
        "what_to_observe": [
            "Numero de chunks: como cambia al modificar el tamano y la estrategia",
            "Distribucion de tamanos: son todos similares o hay mucha variacion?",
            "Coherencia interna: cada chunk trata un solo tema o mezcla varios?",
            "Informacion en los bordes: hay ideas cortadas entre dos chunks consecutivos?",
            "Impacto en la recuperacion: los chunks recuperados realmente contienen la respuesta?",
            "Redundancia: con overlap alto, cuanta informacion se repite entre chunks?",
        ],
    },
    # ------------------------------------------------------------------
    # METADATA
    # ------------------------------------------------------------------
    "metadata": {
        "stage": "metadata",
        "title": "Enriquecimiento con Metadata",
        "description": (
            "La metadata es informacion adicional que se asocia a cada chunk "
            "para mejorar la recuperacion y organizacion. Puede incluir el "
            "titulo de la seccion, el nombre del documento, la fecha, etiquetas "
            "tematicas o la clasificacion de sensibilidad. Una buena metadata "
            "permite filtrar y priorizar resultados de forma precisa."
        ),
        "key_concepts": [
            {
                "title": "Que es la metadata y por que importa",
                "explanation": (
                    "La metadata es 'datos sobre los datos'. En un sistema RAG, "
                    "cada chunk tiene su contenido textual (lo que se busca "
                    "semanticamente) y su metadata (lo que permite filtrar, "
                    "ordenar y contextualizar). Sin metadata, la unica forma "
                    "de buscar es por similitud de texto. Con metadata, puedes "
                    "acotar la busqueda: 'solo en el capitulo 3', 'solo documentos "
                    "de 2024', 'solo contenido publico'."
                ),
            },
            {
                "title": "Metadata automatica vs. manual",
                "explanation": (
                    "La metadata automatica se genera sin intervencion humana: "
                    "nombre del archivo, fecha de creacion, numero de pagina, "
                    "tamano del chunk. La metadata manual la agrega un usuario: "
                    "etiquetas tematicas, clasificacion de sensibilidad, notas. "
                    "La automatica es escalable pero generica; la manual es "
                    "precisa pero costosa de mantener."
                ),
            },
            {
                "title": "Filtrado por metadata en la recuperacion",
                "explanation": (
                    "Durante la busqueda, la metadata permite aplicar pre-filtros "
                    "antes de la busqueda semantica. Por ejemplo, si un usuario "
                    "solo tiene acceso a documentos publicos, puedes filtrar por "
                    "sensibilidad antes de buscar. Esto mejora tanto la precision "
                    "como la seguridad del sistema."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Metadata abundante (heavy)",
                "pros": [
                    "Mas opciones de filtrado y facetado",
                    "Mejor precision en la recuperacion",
                    "Facilita el control de acceso y la gobernanza",
                    "Permite analytics sobre el contenido indexado",
                ],
                "cons": [
                    "Mayor costo de mantenimiento y actualizacion",
                    "Riesgo de metadata desactualizada o incorrecta",
                    "Aumenta la complejidad del pipeline de ingesta",
                    "Puede ralentizar la indexacion si hay demasiados campos",
                ],
            },
            {
                "option": "Metadata minima",
                "pros": [
                    "Simple de implementar y mantener",
                    "Menos puntos de fallo",
                    "Pipeline de ingesta mas rapido",
                    "Menor costo de almacenamiento",
                ],
                "cons": [
                    "Opciones de filtrado limitadas",
                    "No permite control de acceso granular",
                    "Dificil de implementar busquedas facetadas",
                    "Menor precision en la recuperacion",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Filtrar por seccion del documento",
                "description": (
                    "Asigna metadata de seccion a los chunks y luego filtra "
                    "la busqueda por seccion. Observa como cambia la precision."
                ),
                "steps": [
                    "Procesa un documento con chunking por encabezados para generar metadata de seccion",
                    "Haz una busqueda sin filtros y observa los resultados",
                    "Repite la misma busqueda filtrando por una seccion especifica",
                    "Compara la precision: el filtro elimino resultados irrelevantes?",
                ],
            },
            {
                "title": "Agregar etiquetas personalizadas",
                "description": (
                    "Agrega etiquetas tematicas manuales a algunos chunks y "
                    "usa esas etiquetas para filtrar resultados."
                ),
                "steps": [
                    "Selecciona algunos chunks y asignales etiquetas tematicas",
                    "Realiza una busqueda filtrando por una etiqueta",
                    "Observa si los resultados son mas relevantes que sin filtro",
                    "Prueba a combinar filtros de metadata con busqueda semantica",
                ],
            },
            {
                "title": "Probar clasificacion de sensibilidad",
                "description": (
                    "Clasifica chunks por nivel de sensibilidad y simula "
                    "restricciones de acceso durante la recuperacion."
                ),
                "steps": [
                    "Clasifica algunos chunks como 'confidencial' o 'restringido'",
                    "Realiza una busqueda como usuario con acceso completo",
                    "Repite la busqueda simulando un usuario con acceso limitado",
                    "Verifica que los chunks restringidos no aparecen en la segunda busqueda",
                ],
            },
        ],
        "what_to_observe": [
            "Precision del filtrado: los filtros de metadata eliminan ruido sin perder resultados relevantes?",
            "Cobertura de la metadata: todos los chunks tienen metadata util o hay huecos?",
            "Consistencia: la metadata automatica es coherente entre chunks del mismo documento?",
            "Impacto en la recuperacion: cuanto mejora la precision al usar filtros de metadata?",
        ],
    },
    # ------------------------------------------------------------------
    # INDEXING
    # ------------------------------------------------------------------
    "indexing": {
        "stage": "indexing",
        "title": "Indexacion y Embeddings",
        "description": (
            "La indexacion convierte los chunks de texto en representaciones "
            "numericas (embeddings) y los almacena en un vector store que "
            "permite busquedas por similitud. Es el paso que transforma texto "
            "legible por humanos en vectores comparables por maquinas."
        ),
        "key_concepts": [
            {
                "title": "Embeddings: de texto a numeros",
                "explanation": (
                    "Un embedding es un vector de numeros (por ejemplo, 768 o "
                    "1536 dimensiones) que representa el significado de un texto. "
                    "Textos con significados similares producen vectores cercanos "
                    "en el espacio vectorial. Esto permite buscar por significado "
                    "en lugar de por coincidencia exacta de palabras. La oracion "
                    "'el gato duerme' estara cerca de 'el felino descansa' aunque "
                    "no comparten ninguna palabra."
                ),
            },
            {
                "title": "Vector stores y busqueda por similitud",
                "explanation": (
                    "Un vector store es una base de datos optimizada para buscar "
                    "los vectores mas cercanos a un vector de consulta. Usa "
                    "algoritmos como HNSW o IVF para hacer esta busqueda "
                    "eficientemente sin comparar contra todos los vectores. "
                    "La metrica mas comun es la similitud coseno, que mide "
                    "el angulo entre dos vectores ignorando su magnitud."
                ),
            },
            {
                "title": "TF-IDF vs. embeddings neuronales",
                "explanation": (
                    "TF-IDF es un metodo clasico que representa textos como vectores "
                    "dispersos basados en frecuencia de palabras. Es rapido y no "
                    "requiere GPU, pero no captura sinonimos ni significado. Los "
                    "embeddings neuronales (como los de OpenAI o Sentence Transformers) "
                    "producen vectores densos que capturan significado semantico, "
                    "pero son mas costosos de calcular."
                ),
            },
            {
                "title": "Visualizacion 2D de embeddings",
                "explanation": (
                    "Las visualizaciones 2D (usando t-SNE o UMAP) proyectan los "
                    "vectores de alta dimension a 2 dimensiones para que puedas "
                    "verlos en una grafica. Esto es util para identificar clusters "
                    "y patrones, PERO tiene una limitacion importante: la proyeccion "
                    "pierde informacion. Dos puntos que aparecen cercanos en 2D "
                    "podrian no estar tan cerca en el espacio original, y viceversa. "
                    "Usa la visualizacion para intuiciones generales, no para "
                    "conclusiones precisas sobre distancias."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Embeddings neuronales (semanticos)",
                "pros": [
                    "Capturan significado: sinonimos y parafraseos funcionan",
                    "Manejan bien consultas en lenguaje natural",
                    "Funcionan entre idiomas con modelos multilingues",
                    "Representan matices y contexto",
                ],
                "cons": [
                    "Requieren mas recursos computacionales (GPU ideal)",
                    "Tienen un limite de tokens por texto (ej. 512 tokens)",
                    "Son una 'caja negra': dificil entender por que dos textos son similares",
                    "Pueden tener sesgos del corpus de entrenamiento",
                ],
            },
            {
                "option": "TF-IDF (basado en frecuencia)",
                "pros": [
                    "Rapido y ligero: no requiere GPU ni modelos pesados",
                    "Transparente: puedes ver exactamente que palabras aportan al score",
                    "Excelente para coincidencia exacta de terminos tecnicos",
                    "No tiene limite de longitud de texto",
                ],
                "cons": [
                    "No captura sinonimos: 'coche' y 'automovil' son palabras distintas",
                    "No entiende contexto ni orden de palabras",
                    "Los vectores son muy grandes (dimension = tamano del vocabulario)",
                    "No funciona bien con consultas en lenguaje natural",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Indexar y visualizar embeddings",
                "description": (
                    "Indexa tu documento y observa la visualizacion 2D. Busca "
                    "patrones: chunks del mismo tema deberian aparecer juntos."
                ),
                "steps": [
                    "Procesa un documento completo hasta la etapa de indexacion",
                    "Observa la visualizacion 2D de los embeddings",
                    "Identifica clusters: corresponden a temas del documento?",
                    "Busca outliers: hay chunks que estan lejos de todos los demas?",
                    "Recuerda: la distancia 2D es aproximada, no exacta",
                ],
            },
            {
                "title": "Comparar TF-IDF vs embeddings semanticos",
                "description": (
                    "Si tienes ambos disponibles, indexa con cada metodo y "
                    "compara como responden a la misma consulta."
                ),
                "steps": [
                    "Indexa el documento con embeddings semanticos",
                    "Haz una busqueda con una frase natural: 'como funciona el proceso'",
                    "Indexa el mismo documento con TF-IDF",
                    "Repite la misma busqueda y compara los resultados",
                    "Prueba con una busqueda con terminos exactos y compara de nuevo",
                ],
            },
        ],
        "what_to_observe": [
            "Clusters en la visualizacion: los chunks tematicos se agrupan?",
            "Outliers: hay chunks aislados? Puede indicar contenido atipico o ruido",
            "Dimensionalidad: recuerda que ves una proyeccion 2D de cientos de dimensiones",
            "Diferencias TF-IDF vs semantico: que tipo de consultas funciona mejor con cada uno?",
            "Tiempo de indexacion: cuanto tarda con diferentes modelos de embedding?",
        ],
    },
    # ------------------------------------------------------------------
    # RETRIEVAL
    # ------------------------------------------------------------------
    "retrieval": {
        "stage": "retrieval",
        "title": "Recuperacion de Informacion",
        "description": (
            "La recuperacion es el momento en que el sistema busca los chunks "
            "mas relevantes para responder una pregunta. La estrategia de "
            "recuperacion, la cantidad de resultados (top_k) y los filtros "
            "aplicados determinan que informacion llega al modelo generativo "
            "y, por tanto, la calidad de la respuesta final."
        ),
        "key_concepts": [
            {
                "title": "Estrategias de recuperacion",
                "explanation": (
                    "Existen varias estrategias: la busqueda vectorial (semantica) "
                    "encuentra chunks por similitud de significado; BM25 busca por "
                    "coincidencia de palabras clave; la busqueda hibrida combina "
                    "ambas; y la busqueda filtrada aplica restricciones de metadata "
                    "antes o despues de la busqueda semantica. Cada una tiene "
                    "fortalezas distintas."
                ),
            },
            {
                "title": "Scores de similitud",
                "explanation": (
                    "Cada chunk recuperado tiene un score que indica cuan relevante "
                    "es para la consulta. En busqueda vectorial, suele ser la similitud "
                    "coseno (0 a 1, donde 1 es identico). Un score alto no garantiza "
                    "que el chunk contenga la respuesta: solo indica similitud "
                    "semantica con la pregunta. Es importante revisar los chunks, "
                    "no solo confiar en los scores."
                ),
            },
            {
                "title": "El parametro top_k",
                "explanation": (
                    "top_k determina cuantos chunks se recuperan. Un top_k bajo (3-5) "
                    "es mas preciso pero puede perder informacion relevante. Un "
                    "top_k alto (10-20) recupera mas contexto pero incluye chunks "
                    "menos relevantes que pueden confundir al modelo generativo. "
                    "Ademas, mas chunks implica mas tokens, lo que aumenta el "
                    "costo y puede exceder la ventana de contexto del LLM."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Busqueda vectorial (semantica)",
                "pros": [
                    "Encuentra resultados semanticamente relevantes aunque no compartan palabras",
                    "Funciona bien con preguntas en lenguaje natural",
                    "Maneja sinonimos y parafraseos automaticamente",
                ],
                "cons": [
                    "Puede perder coincidencias exactas de terminos tecnicos",
                    "Los scores pueden ser enganosos: alta similitud no implica relevancia",
                    "Depende de la calidad del modelo de embedding",
                ],
            },
            {
                "option": "BM25 (busqueda por keywords)",
                "pros": [
                    "Excelente para terminos tecnicos, codigos y nombres propios",
                    "Transparente: puedes ver que palabras contribuyen al score",
                    "Rapido y no requiere modelos de embedding",
                ],
                "cons": [
                    "No entiende sinonimos: 'carro' y 'vehiculo' son distintos",
                    "No maneja bien preguntas en lenguaje natural",
                    "Sensible al vocabulario exacto del documento",
                ],
            },
            {
                "option": "Busqueda hibrida (vector + BM25)",
                "pros": [
                    "Combina lo mejor de ambos mundos",
                    "Captura tanto similitud semantica como coincidencia exacta",
                    "Mas robusta ante diferentes tipos de consulta",
                ],
                "cons": [
                    "Requiere calibrar el peso relativo de cada componente",
                    "Mayor complejidad de implementacion",
                    "Puede ser mas lento que una sola estrategia",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar busqueda vectorial vs BM25",
                "description": (
                    "Haz la misma pregunta con ambas estrategias y compara "
                    "los chunks recuperados y sus scores."
                ),
                "steps": [
                    "Elige una pregunta que combine terminos tecnicos con lenguaje natural",
                    "Ejecuta la busqueda con estrategia vectorial",
                    "Ejecuta la misma busqueda con BM25",
                    "Compara los resultados: son los mismos chunks? En el mismo orden?",
                    "Identifica que estrategia encontro la informacion mas relevante",
                ],
            },
            {
                "title": "Agregar filtros de metadata",
                "description": (
                    "Agrega filtros de metadata a la busqueda y observa como "
                    "cambia la precision de los resultados."
                ),
                "steps": [
                    "Haz una busqueda amplia sin filtros y anota los resultados",
                    "Agrega un filtro de metadata (ej: seccion, fecha, tipo)",
                    "Repite la misma busqueda con el filtro activado",
                    "Compara: el filtro elimino ruido sin perder resultados relevantes?",
                ],
            },
            {
                "title": "Variar top_k y observar la caida de relevancia",
                "description": (
                    "Incrementa top_k gradualmente y observa como la relevancia "
                    "de los resultados decrece a medida que te alejas de los "
                    "mejores chunks."
                ),
                "steps": [
                    "Configura top_k en 3 y ejecuta una busqueda",
                    "Revisa la relevancia de cada chunk: son todos utiles?",
                    "Aumenta top_k a 5, luego a 10",
                    "Observa a partir de que posicion los chunks dejan de ser relevantes",
                    "Nota como los scores caen: hay un 'corte' natural de relevancia?",
                ],
            },
        ],
        "what_to_observe": [
            "Distribucion de scores: hay un corte claro entre chunks relevantes e irrelevantes?",
            "Relevancia real vs score: un score alto siempre corresponde a un chunk util?",
            "Falsos positivos: chunks con score alto pero contenido irrelevante para la pregunta",
            "Cobertura: la respuesta completa esta en los chunks recuperados o falta informacion?",
            "Efecto de top_k: a partir de que valor los resultados adicionales son solo ruido?",
        ],
    },
    # ------------------------------------------------------------------
    # GENERATION
    # ------------------------------------------------------------------
    "generation": {
        "stage": "generation",
        "title": "Generacion de Respuestas",
        "description": (
            "La generacion es la etapa final del pipeline RAG: se toman los "
            "chunks recuperados, se construye un prompt con el contexto y la "
            "pregunta del usuario, y se envia a un modelo de lenguaje (LLM) "
            "para generar una respuesta fundamentada en el contenido recuperado."
        ),
        "key_concepts": [
            {
                "title": "El proceso RAG completo: contexto + pregunta = respuesta",
                "explanation": (
                    "El modelo generativo recibe un prompt que incluye: (1) los "
                    "chunks recuperados como contexto, (2) la pregunta del usuario, "
                    "y (3) instrucciones sobre como responder. El modelo usa el "
                    "contexto para fundamentar su respuesta, reduciendo las "
                    "alucinaciones comparado con responder sin contexto."
                ),
            },
            {
                "title": "Grounding y alucinaciones",
                "explanation": (
                    "El 'grounding' (anclaje) significa que la respuesta esta "
                    "basada en la informacion proporcionada en el contexto, no "
                    "en el conocimiento general del modelo. Una alucinacion "
                    "ocurre cuando el modelo genera informacion que no esta en "
                    "el contexto y que puede ser incorrecta. El diseno del "
                    "prompt y la calidad de los chunks recuperados son los "
                    "principales factores para minimizar alucinaciones."
                ),
            },
            {
                "title": "Ingenieria de prompts para RAG",
                "explanation": (
                    "El prompt que envuelve el contexto y la pregunta es crucial. "
                    "Un buen prompt instruye al modelo a: responder solo con "
                    "informacion del contexto, indicar cuando no tiene suficiente "
                    "informacion, citar las fuentes, y mantener un tono adecuado. "
                    "Pequenos cambios en el prompt pueden producir grandes "
                    "diferencias en la calidad de las respuestas."
                ),
            },
            {
                "title": "Impacto de la seleccion de chunks",
                "explanation": (
                    "La calidad de la respuesta depende directamente de los "
                    "chunks seleccionados. Si los chunks no contienen la respuesta, "
                    "el modelo no puede inventarla correctamente (o si lo hace, "
                    "sera una alucinacion). Si los chunks contienen demasiada "
                    "informacion irrelevante, la respuesta puede ser difusa o "
                    "perder el foco. Todo el pipeline anterior culmina aqui."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Contexto amplio (muchos chunks)",
                "pros": [
                    "Mayor probabilidad de incluir toda la informacion necesaria",
                    "El modelo puede sintetizar informacion de multiples fuentes",
                    "Reduce el riesgo de perder detalles importantes",
                ],
                "cons": [
                    "Mayor costo por consumo de tokens",
                    "El modelo puede perder el foco entre tanta informacion",
                    "Puede exceder la ventana de contexto del LLM",
                    "Chunks irrelevantes pueden introducir ruido en la respuesta",
                ],
            },
            {
                "option": "Contexto reducido (pocos chunks selectos)",
                "pros": [
                    "Respuestas mas enfocadas y concisas",
                    "Menor costo por menos tokens",
                    "Menor riesgo de que el modelo se distraiga con informacion irrelevante",
                ],
                "cons": [
                    "Riesgo de perder informacion relevante que no se recupero",
                    "El modelo puede no tener suficiente contexto para responder completamente",
                    "Respuestas pueden ser incompletas si la informacion esta distribuida",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar respuestas con distintas estrategias de recuperacion",
                "description": (
                    "Usa la misma pregunta pero cambia la estrategia de "
                    "recuperacion para ver como afecta la respuesta generada."
                ),
                "steps": [
                    "Elige una pregunta que requiera informacion especifica del documento",
                    "Genera una respuesta usando busqueda vectorial con top_k=3",
                    "Genera otra respuesta con BM25 y top_k=3",
                    "Genera una tercera con busqueda hibrida",
                    "Compara las tres respuestas: cual es mas precisa? Cual alucina mas?",
                ],
            },
            {
                "title": "Detectar alucinaciones",
                "description": (
                    "Haz una pregunta cuya respuesta NO este en el documento "
                    "y observa si el modelo alucina o reconoce que no tiene "
                    "la informacion."
                ),
                "steps": [
                    "Formula una pregunta sobre un tema que no aparece en tu documento",
                    "Genera la respuesta y revisala cuidadosamente",
                    "Verifica: el modelo indico que no tiene la informacion?",
                    "O invento una respuesta plausible pero incorrecta?",
                    "Prueba con diferentes prompts a ver cual maneja mejor esta situacion",
                ],
            },
        ],
        "what_to_observe": [
            "Atribucion de fuentes: la respuesta indica de donde saco la informacion?",
            "Precision factual: la respuesta es coherente con el contenido de los chunks?",
            "Alucinaciones: hay informacion en la respuesta que no esta en ningun chunk?",
            "Completitud: la respuesta aborda todos los aspectos de la pregunta?",
            "Efecto del prompt: como cambia la respuesta al modificar las instrucciones del prompt?",
        ],
    },
    # ------------------------------------------------------------------
    # SENSITIVITY
    # ------------------------------------------------------------------
    "sensitivity": {
        "stage": "sensitivity",
        "title": "Clasificacion de Sensibilidad",
        "description": (
            "La clasificacion de sensibilidad asigna un nivel de confidencialidad "
            "a cada chunk de contenido. Esto permite implementar control de acceso "
            "durante la recuperacion, asegurando que los usuarios solo vean "
            "informacion para la que tienen autorizacion."
        ),
        "key_concepts": [
            {
                "title": "Que es la clasificacion de sensibilidad",
                "explanation": (
                    "Es el proceso de etiquetar cada fragmento de texto con un "
                    "nivel de confidencialidad. Esto puede hacerse manualmente "
                    "(un humano revisa y clasifica) o automaticamente (un modelo "
                    "detecta patrones como numeros de identificacion, datos "
                    "financieros o informacion personal)."
                ),
            },
            {
                "title": "Niveles de sensibilidad",
                "explanation": (
                    "Los niveles tipicos son: Publico (cualquiera puede verlo), "
                    "Interno (solo empleados), Confidencial (acceso restringido), "
                    "Restringido (solo personas autorizadas), y PII (informacion "
                    "personal identificable que requiere proteccion legal). Cada "
                    "organizacion puede definir sus propios niveles segun sus "
                    "politicas de seguridad."
                ),
            },
            {
                "title": "Sensibilidad y filtrado en la recuperacion",
                "explanation": (
                    "Durante la recuperacion, el sistema puede filtrar chunks "
                    "segun el nivel de acceso del usuario. Un usuario con acceso "
                    "'interno' no deberia ver chunks clasificados como "
                    "'confidencial' o 'restringido'. Este filtrado se aplica "
                    "ANTES de la busqueda semantica para evitar fugas de "
                    "informacion incluso a nivel de scores."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Clasificacion estricta (conservadora)",
                "pros": [
                    "Minimiza el riesgo de fuga de informacion sensible",
                    "Cumple con regulaciones de privacidad (GDPR, etc.)",
                    "Genera confianza en el sistema",
                ],
                "cons": [
                    "Puede sobre-clasificar y restringir contenido innecesariamente",
                    "Reduce la cantidad de informacion disponible para la recuperacion",
                    "Mayor carga operativa para gestionar las clasificaciones",
                ],
            },
            {
                "option": "Clasificacion permisiva",
                "pros": [
                    "Mas contenido disponible para la recuperacion",
                    "Menor carga operativa",
                    "Respuestas mas completas al tener acceso a mas informacion",
                ],
                "cons": [
                    "Mayor riesgo de exponer informacion sensible",
                    "Puede incumplir regulaciones de privacidad",
                    "Dificil de justificar ante auditorias de seguridad",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Clasificar y filtrar por sensibilidad",
                "description": (
                    "Clasifica algunos chunks como confidenciales y observa "
                    "como el sistema los maneja durante la recuperacion."
                ),
                "steps": [
                    "Selecciona chunks que contengan informacion sensible (nombres, datos, etc.)",
                    "Clasifica esos chunks como 'confidencial' o 'restringido'",
                    "Realiza una busqueda como usuario con acceso completo y anota los resultados",
                    "Repite como usuario con acceso limitado (ej: solo 'publico')",
                    "Verifica que los chunks confidenciales no aparecen en la segunda busqueda",
                ],
            },
            {
                "title": "Detectar PII automaticamente",
                "description": (
                    "Prueba la deteccion automatica de informacion personal "
                    "identificable y verifica su precision."
                ),
                "steps": [
                    "Sube un documento que contenga nombres, emails o telefonos",
                    "Ejecuta la clasificacion automatica de PII",
                    "Revisa que chunks fueron marcados y si la deteccion fue correcta",
                    "Busca falsos positivos (chunks marcados que no contienen PII)",
                    "Busca falsos negativos (PII no detectado)",
                ],
            },
        ],
        "what_to_observe": [
            "Chunks filtrados: se excluyen correctamente los chunks restringidos segun el nivel de acceso?",
            "Simulacion de control de acceso: el sistema se comporta diferente segun el perfil del usuario?",
            "Precision de la clasificacion automatica: cuantos falsos positivos y negativos hay?",
            "Impacto en la cobertura: cuanta informacion se pierde al aplicar filtros de sensibilidad?",
            "Consistencia: chunks similares reciben la misma clasificacion?",
        ],
    },
}


def _get_content_for_lang(lang: str) -> dict[str, dict]:
    """Return the content dict for a given language, falling back to Spanish."""
    if lang == "en":
        try:
            from .content_en import EN_CONTENT
            return EN_CONTENT
        except ImportError:
            pass
    elif lang == "pt":
        try:
            from .content_pt import PT_CONTENT
            return PT_CONTENT
        except ImportError:
            pass
    return _CONTENT


_FALLBACK_MSGS: dict[str, tuple[str, str]] = {
    "es": ("Etapa: {stage}", "El contenido educativo para la etapa '{stage}' aun no esta disponible. Las etapas disponibles son: {stages}."),
    "en": ("Stage: {stage}", "Educational content for stage '{stage}' is not yet available. Available stages: {stages}."),
    "pt": ("Etapa: {stage}", "O conteudo educacional para a etapa '{stage}' ainda nao esta disponivel. Etapas disponiveis: {stages}."),
}


def get_educational_content(stage: str, lang: str = "es") -> dict:
    """Return educational content for a pipeline stage.

    Args:
        stage: Stage identifier (extraction, preprocessing, chunking,
            metadata, indexing, retrieval, generation, sensitivity).
        lang: Language code ('es', 'en', 'pt'). Defaults to 'es'.

    Returns:
        Dictionary with structured educational content.
    """
    content_dict = _get_content_for_lang(lang)
    content = content_dict.get(stage)
    if content is not None:
        return content

    # Fallback: try Spanish
    if lang != "es":
        content = _CONTENT.get(stage)
        if content is not None:
            return content

    title_tmpl, desc_tmpl = _FALLBACK_MSGS.get(lang, _FALLBACK_MSGS["es"])
    available = ", ".join(sorted(_CONTENT.keys()))
    return {
        "stage": stage,
        "title": title_tmpl.format(stage=stage),
        "description": desc_tmpl.format(stage=stage, stages=available),
        "key_concepts": [],
        "pros_cons": [],
        "experiments": [],
        "what_to_observe": [],
    }


def get_all_stages() -> list[str]:
    """Devuelve la lista de todas las etapas disponibles en orden logico."""
    return [
        "extraction",
        "preprocessing",
        "chunking",
        "metadata",
        "indexing",
        "retrieval",
        "generation",
        "sensitivity",
    ]


def get_all_educational_content(lang: str = "es") -> dict[str, dict]:
    """Return all educational content indexed by stage."""
    return {stage: get_educational_content(stage, lang=lang) for stage in get_all_stages()}
