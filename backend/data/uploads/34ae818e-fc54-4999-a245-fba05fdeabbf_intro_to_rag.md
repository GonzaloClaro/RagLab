# Introducción a Retrieval-Augmented Generation (RAG)

## ¿Qué es RAG?

Retrieval-Augmented Generation (RAG) es una técnica que combina la capacidad de generación de texto de los modelos de lenguaje grandes (LLMs) con la búsqueda de información en bases de conocimiento externas. En lugar de depender únicamente del conocimiento almacenado en los parámetros del modelo durante el entrenamiento, RAG permite al modelo consultar fuentes de datos actualizadas y específicas para generar respuestas más precisas y fundamentadas.

## ¿Por qué existe RAG?

Los LLMs tienen limitaciones importantes:

- **Conocimiento estático**: Solo saben lo que aprendieron durante el entrenamiento.
- **Alucinaciones**: Pueden generar información incorrecta con alta confianza.
- **Falta de fuentes**: No pueden citar de dónde viene su información.
- **Datos privados**: No tienen acceso a documentos internos o corporativos.

RAG resuelve estos problemas al dar al modelo acceso a documentos relevantes en el momento de la consulta.

## Componentes del Pipeline RAG

### 1. Ingesta de documentos

El primer paso es cargar los documentos en el sistema. Esto incluye:

- Extracción de texto desde formatos como PDF, DOCX, HTML
- Limpieza y normalización del texto
- Almacenamiento estructurado

### 2. Chunking (fragmentación)

Los documentos se dividen en fragmentos más pequeños llamados "chunks". Esto es necesario porque:

- Los modelos tienen límites de contexto
- Fragmentos más pequeños permiten búsquedas más precisas
- Se reduce el ruido al enviar solo información relevante

Las estrategias comunes incluyen:

- **Tamaño fijo**: Dividir cada N caracteres o tokens
- **Por párrafos**: Respetar las divisiones naturales del texto
- **Por secciones**: Usar encabezados como delimitadores
- **Semántico**: Dividir cuando cambia el tema

### 3. Embeddings

Cada chunk se convierte en un vector numérico (embedding) que captura su significado semántico.

### 4. Indexación

Los embeddings se almacenan en una base de datos vectorial (como FAISS, Chroma o Qdrant) que permite búsquedas rápidas por similitud.

### 5. Retrieval (recuperación)

Cuando el usuario hace una pregunta:
1. La pregunta se convierte en un embedding
2. Se buscan los chunks más similares en el índice
3. Se aplican filtros opcionales (metadata, sensibilidad)
4. Se seleccionan los top-K chunks más relevantes

### 6. Generación

Los chunks recuperados se incluyen como contexto en el prompt del LLM.

## Métricas y evaluación

Para evaluar un sistema RAG se consideran:
- Precisión del retrieval
- Recall
- Fidelidad (grounding)
- Relevancia
- Alucinaciones

## Desafíos comunes

### Chunking inadecuado
Si los chunks son muy grandes, incluyen demasiado ruido. Si son muy pequeños, pueden perder contexto importante.

### Calidad del retrieval
Un retrieval deficiente lleva a respuestas incorrectas.

### Metadata insuficiente
Sin metadata adecuada, no se pueden aplicar filtros útiles.

## Conclusión

RAG es una de las técnicas más prácticas y efectivas para hacer que los LLMs sean útiles en contextos empresariales y educativos.