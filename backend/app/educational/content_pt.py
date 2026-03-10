"""
Conteudo educativo para o RAG Learning Lab.

Este modulo contem todo o material didatico estruturado por etapa
do pipeline RAG. O conteudo e consumido pela UI para ensinar
aos usuarios como funciona cada fase do processo.
"""

from typing import Optional


PT_CONTENT: dict[str, dict] = {
    # ------------------------------------------------------------------
    # EXTRACTION
    # ------------------------------------------------------------------
    "extraction": {
        "stage": "extraction",
        "title": "Extracao de Texto",
        "description": (
            "A extracao de texto e o primeiro passo do pipeline RAG: "
            "converter documentos em diferentes formatos (PDF, DOCX, HTML, TXT) "
            "em texto puro utilizavel. A qualidade desta etapa determina o "
            "teto de qualidade de todo o sistema, porque nenhuma etapa posterior "
            "consegue recuperar informacoes que foram perdidas aqui."
        ),
        "key_concepts": [
            {
                "title": "Formatos de origem",
                "explanation": (
                    "Cada formato tem seus proprios desafios. Os PDFs podem conter "
                    "texto como imagem (exigindo OCR), os DOCX possuem estrutura "
                    "XML interna, e o HTML mistura conteudo com marcacao. Entender "
                    "o formato de origem e fundamental para escolher a estrategia de "
                    "extracao correta."
                ),
            },
            {
                "title": "Extracao limpa vs. extracao bruta",
                "explanation": (
                    "A extracao bruta (raw) despeja todo o conteudo tal como esta, "
                    "incluindo cabecalhos, rodapes, numeros de pagina e "
                    "artefatos. A extracao limpa aplica heuristicas para "
                    "eliminar ruido, mas corre o risco de descartar conteudo "
                    "relevante. O equilibrio entre ambas depende do tipo de documento."
                ),
            },
            {
                "title": "Preservacao de estrutura",
                "explanation": (
                    "Alguns documentos possuem estrutura significativa: titulos, "
                    "listas, tabelas. Preservar essa estrutura facilita etapas "
                    "posteriores como o chunking por cabecalhos. Perde-la obriga "
                    "o uso de estrategias de segmentacao menos precisas."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Extracao bruta (raw)",
                "pros": [
                    "Nenhum conteudo do documento original e perdido",
                    "Processo simples e reproduzivel",
                    "Util como linha de base para comparacao",
                ],
                "cons": [
                    "Inclui ruido: cabecalhos repetidos, rodapes, numeracao",
                    "Pode conter caracteres ilegiveis ou artefatos de formatacao",
                    "Paragrafos podem aparecer misturados ou em ordem incorreta",
                ],
            },
            {
                "option": "Extracao limpa (cleaned)",
                "pros": [
                    "Texto mais legivel e pronto para processamento",
                    "Menos ruido melhora a qualidade do chunking e da busca",
                    "Reduz o tamanho do texto, economizando tokens",
                ],
                "cons": [
                    "Risco de eliminar conteudo relevante por engano",
                    "As heuristicas de limpeza podem nao funcionar com todos os documentos",
                    "Requer calibracao conforme o tipo de documento",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar extracao bruta vs. limpa",
                "description": (
                    "Faca upload de um mesmo documento e observe a diferenca entre o "
                    "texto bruto e o texto limpo. Procure conteudo que tenha sido "
                    "perdido ou ruido que tenha sido eliminado corretamente."
                ),
                "steps": [
                    "Faca upload de um documento PDF com cabecalhos e rodapes",
                    "Observe o texto extraido no modo bruto",
                    "Ative a limpeza e compare o resultado",
                    "Verifique se nenhum conteudo importante foi perdido",
                ],
            },
            {
                "title": "Testar com e sem remocao de cabecalhos",
                "description": (
                    "Os cabecalhos repetidos em cada pagina contaminam os "
                    "chunks. Teste removendo-os e observe como melhora a "
                    "coerencia do texto resultante."
                ),
                "steps": [
                    "Faca upload de um documento com cabecalho repetido em cada pagina",
                    "Extraia sem remover cabecalhos e revise os chunks gerados",
                    "Ative a remocao de cabecalhos e compare",
                    "Note como muda a qualidade dos chunks",
                ],
            },
        ],
        "what_to_observe": [
            "Conteudo ausente: paragrafos ou secoes que desapareceram durante a extracao",
            "Texto ilegivel: caracteres estranhos, codificacao quebrada ou simbolos sem sentido",
            "Paragrafos fundidos: dois paragrafos distintos que aparecem como um so",
            "Ruido residual: numeros de pagina, cabecalhos repetidos, notas de rodape duplicadas",
            "Ordem do conteudo: se o texto respeita o fluxo logico do documento original",
        ],
    },
    # ------------------------------------------------------------------
    # PREPROCESSING
    # ------------------------------------------------------------------
    "preprocessing": {
        "stage": "preprocessing",
        "title": "Pre-processamento de Texto",
        "description": (
            "O pre-processamento transforma o texto extraido para melhorar a "
            "qualidade da recuperacao. Inclui operacoes como normalizar "
            "maiusculas, eliminar caracteres especiais e segmentar secoes. "
            "Cada transformacao implica um compromisso entre uniformidade e "
            "preservacao de informacao."
        ),
        "key_concepts": [
            {
                "title": "Por que o pre-processamento importa",
                "explanation": (
                    "Um bom pre-processamento melhora a qualidade das buscas "
                    "porque reduz a variabilidade superficial do texto. Se 'RAG' "
                    "e 'rag' forem tratados como palavras diferentes, o sistema pode "
                    "perder resultados relevantes. Mas normalizar demais pode "
                    "eliminar informacao util."
                ),
            },
            {
                "title": "Normalizacao de texto",
                "explanation": (
                    "Inclui converter para minusculas, remover acentos, expandir "
                    "abreviacoes e unificar formatos de data. Cada operacao "
                    "reduz a variedade do texto ao custo de perder nuances."
                ),
            },
            {
                "title": "Segmentacao por secoes",
                "explanation": (
                    "Dividir o documento em secoes logicas antes do chunking "
                    "permite que cada chunk pertenca a uma secao coerente. "
                    "Isso e especialmente util em documentos longos com estrutura "
                    "clara, como manuais ou relatorios."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Converter para minusculas",
                "pros": [
                    "Melhora o matching: 'Python' e 'python' sao tratados de forma igual",
                    "Reduz a dimensionalidade do vocabulario",
                    "Simples de implementar e conceitualmente reversivel",
                ],
                "cons": [
                    "Perdem-se nomes proprios: 'Apple' (empresa) vs 'apple' (fruta)",
                    "Siglas perdem significado: 'NASA' vira 'nasa'",
                    "Em alguns idiomas, as maiusculas sao semanticamente importantes",
                ],
            },
            {
                "option": "Remover caracteres especiais",
                "pros": [
                    "Reduz ruido no texto",
                    "Evita problemas de tokenizacao",
                    "Melhora a consistencia do embedding",
                ],
                "cons": [
                    "Perdem-se formulas matematicas e codigo-fonte",
                    "Simbolos como '@', '#' e '$' podem ser semanticamente relevantes",
                    "URLs e emails ficam inutilizaveis",
                ],
            },
            {
                "option": "Remover stopwords",
                "pros": [
                    "Reduz o tamanho do texto",
                    "Pode melhorar a precisao na busca por palavras-chave",
                ],
                "cons": [
                    "Modelos modernos de embeddings ja lidam bem com stopwords",
                    "Frases como 'to be or not to be' perdem completamente o sentido",
                    "Pode afetar negativamente embeddings contextuais",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar com e sem minusculas",
                "description": (
                    "Processe o mesmo texto com e sem conversao para minusculas. "
                    "Busque um termo que apareca em ambas as formas e compare "
                    "os resultados de recuperacao."
                ),
                "steps": [
                    "Faca upload de um documento que contenha nomes proprios e siglas",
                    "Processe com a conversao para minusculas ativada",
                    "Processe sem a conversao e compare os chunks resultantes",
                    "Realize uma busca com um nome proprio e observe as diferencas",
                ],
            },
            {
                "title": "Testar segmentacao por secoes",
                "description": (
                    "Use um documento com estrutura clara (titulos, subtitulos) "
                    "e compare o resultado de segmentar por secoes vs. nao segmentar."
                ),
                "steps": [
                    "Faca upload de um documento com secoes bem definidas",
                    "Processe sem segmentacao e observe os chunks",
                    "Ative a segmentacao por secoes",
                    "Compare se os chunks respeitam os limites logicos do documento",
                ],
            },
        ],
        "what_to_observe": [
            "Perda de informacao: nomes proprios, siglas ou dados que desapareceram",
            "Preservacao estrutural: se as secoes e paragrafos mantem sua coerencia",
            "Impacto na busca: se os resultados melhoram ou pioram apos o pre-processamento",
            "Tamanho do texto: o quanto o volume foi reduzido e se a reducao e desejavel",
        ],
    },
    # ------------------------------------------------------------------
    # CHUNKING  (secao mais extensa por sua importancia)
    # ------------------------------------------------------------------
    "chunking": {
        "stage": "chunking",
        "title": "Chunking: Segmentacao do Texto",
        "description": (
            "O chunking e possivelmente a etapa mais critica do pipeline RAG. "
            "Consiste em dividir o texto em fragmentos (chunks) que serao "
            "indexados e recuperados individualmente. O tamanho, a estrategia "
            "e a sobreposicao dos chunks determinam diretamente a qualidade "
            "das respostas geradas: chunks pequenos demais perdem "
            "contexto, chunks grandes demais diluem a informacao relevante."
        ),
        "key_concepts": [
            {
                "title": "O que e o chunking e por que importa",
                "explanation": (
                    "Quando um usuario faz uma pergunta, o sistema RAG nao busca "
                    "no documento completo: busca nos chunks individuais. "
                    "Se a resposta estiver dividida entre dois chunks sem sobreposicao, "
                    "o sistema pode nao encontra-la. Se um chunk for longo demais, "
                    "a resposta fica diluida em meio a informacao irrelevante. O "
                    "chunking define as 'unidades de conhecimento' do sistema."
                ),
            },
            {
                "title": "O compromisso do tamanho do chunk",
                "explanation": (
                    "Chunks pequenos (100-200 tokens) sao mais precisos, mas perdem "
                    "contexto. Chunks grandes (800-1500 tokens) preservam contexto, "
                    "mas podem misturar temas distintos e diluir a relevancia. "
                    "Nao existe um tamanho universalmente ideal: depende do tipo de "
                    "documento, do tipo de perguntas esperadas e do modelo de "
                    "embedding utilizado."
                ),
            },
            {
                "title": "Sobreposicao (overlap)",
                "explanation": (
                    "O overlap e a quantidade de texto compartilhada entre chunks "
                    "consecutivos. Existe para resolver um problema fundamental: "
                    "quando uma ideia importante cai exatamente no limite entre dois "
                    "chunks, sem overlap essa ideia fica cortada e nenhum dos "
                    "dois chunks a contem completa. Um overlap de 10-20%% do "
                    "tamanho do chunk costuma ser um bom ponto de partida. "
                    "Overlap demais gera redundancia e aumenta o indice; "
                    "overlap de menos arrisca perder informacao nas bordas."
                ),
            },
            {
                "title": "Estrategias de chunking",
                "explanation": (
                    "Existem multiplas estrategias, cada uma otimizada para "
                    "diferentes tipos de conteudo. A escolha da estrategia "
                    "e tao importante quanto o tamanho do chunk. Um documento "
                    "tecnico com secoes claras se beneficia do chunking por "
                    "cabecalhos; um texto narrativo fluido pode funcionar melhor "
                    "com chunking por paragrafos ou semantico."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Chunking de tamanho fixo (fixed_size)",
                "pros": [
                    "Simples e previsivel: cada chunk tem o mesmo tamanho",
                    "Facil de implementar e depurar",
                    "Funciona razoavelmente bem como linha de base",
                    "Controle preciso sobre o numero de tokens por chunk",
                ],
                "cons": [
                    "Corta frases e paragrafos ao meio sem respeitar limites naturais",
                    "Um chunk pode comecar no meio de uma ideia e terminar no meio de outra",
                    "Nao aproveita a estrutura do documento",
                    "Pode separar uma pergunta de sua resposta em um FAQ",
                ],
            },
            {
                "option": "Chunking por paragrafos (paragraph)",
                "pros": [
                    "Respeita limites naturais do texto",
                    "Cada chunk tende a conter uma ideia completa",
                    "Nao requer informacao estrutural adicional",
                    "Boa opcao padrao para texto narrativo",
                ],
                "cons": [
                    "O tamanho dos chunks e variavel e imprevisivel",
                    "Paragrafos muito curtos geram chunks com pouco contexto",
                    "Paragrafos muito longos podem exceder o limite do embedding",
                    "Nao funciona bem com texto que nao tem paragrafos claros",
                ],
            },
            {
                "option": "Chunking por cabecalhos (heading)",
                "pros": [
                    "Aproveita a estrutura logica do documento",
                    "Cada chunk corresponde a uma secao tematica coerente",
                    "Facilita a atribuicao de metadata (titulo da secao)",
                    "Ideal para documentos tecnicos, manuais e relatorios",
                ],
                "cons": [
                    "Requer que o documento tenha cabecalhos bem definidos",
                    "Secoes muito longas geram chunks enormes que precisam de subdivisao",
                    "Secoes muito curtas geram chunks com pouco contexto",
                    "Nao funciona com documentos sem estrutura de cabecalhos",
                ],
            },
            {
                "option": "Chunking semantico (semantic)",
                "pros": [
                    "Agrupa conteudo por similaridade tematica real",
                    "Detecta mudancas de tema automaticamente",
                    "Produz chunks com alta coerencia interna",
                    "Nao depende da estrutura superficial do documento",
                ],
                "cons": [
                    "Computacionalmente custoso: requer calcular embeddings para cada frase",
                    "Menos previsivel: os limites dependem do modelo de embedding",
                    "Pode ser dificil de depurar quando produz resultados inesperados",
                    "O limiar de similaridade para dividir requer calibracao",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar chunk_size 200 vs 800",
                "description": (
                    "Altere o tamanho de chunk e observe como isso afeta a quantidade "
                    "de chunks gerados, seu conteudo e a qualidade da "
                    "recuperacao. Este e o experimento mais revelador para "
                    "entender o impacto do tamanho."
                ),
                "steps": [
                    "Configure chunk_size em 200 e processe seu documento",
                    "Anote quantos chunks foram gerados e revise o conteudo deles",
                    "Mude chunk_size para 800 e reprocesse o mesmo documento",
                    "Compare: quantos chunks ha agora? Os chunks sao mais coerentes?",
                    "Faca a mesma pergunta com ambas as configuracoes e compare os resultados",
                ],
            },
            {
                "title": "Testar overlap 0 vs overlap significativo",
                "description": (
                    "Eliminar o overlap revela o problema da informacao "
                    "cortada nas bordas. Este experimento vai ajudar voce a "
                    "entender por que o overlap existe."
                ),
                "steps": [
                    "Configure overlap em 0 e chunk_size em 300",
                    "Busque uma ideia que voce sabe que esta no documento",
                    "Se nao encontrar, revise as bordas dos chunks: esta cortada?",
                    "Agora configure overlap em 50 e reprocesse",
                    "Repita a busca e observe se agora ela e encontrada",
                ],
            },
            {
                "title": "Chunking por paragrafos vs por cabecalhos",
                "description": (
                    "Use um documento com estrutura clara (titulos e subtitulos) "
                    "e compare como cada estrategia divide o conteudo."
                ),
                "steps": [
                    "Faca upload de um documento com secoes e subsecoes claras",
                    "Aplique chunking por paragrafos e revise os chunks",
                    "Aplique chunking por cabecalhos ao mesmo documento",
                    "Compare: os chunks por cabecalhos respeitam melhor as secoes tematicas?",
                    "Faca uma pergunta especifica sobre uma secao e compare qual estrategia a recupera melhor",
                ],
            },
            {
                "title": "Testar chunking semantico",
                "description": (
                    "O chunking semantico detecta mudancas de tema automaticamente. "
                    "Compare os limites escolhidos pelo modelo com os limites "
                    "naturais que voce identificaria como leitor."
                ),
                "steps": [
                    "Faca upload de um documento que misture varios temas em um texto continuo",
                    "Aplique chunking semantico",
                    "Revise os chunks: os limites coincidem com as mudancas de tema reais?",
                    "Compare com chunking de tamanho fixo sobre o mesmo texto",
                    "Observe se o chunking semantico produz chunks mais coerentes tematicamente",
                ],
            },
        ],
        "what_to_observe": [
            "Numero de chunks: como muda ao modificar o tamanho e a estrategia",
            "Distribuicao de tamanhos: sao todos similares ou ha muita variacao?",
            "Coerencia interna: cada chunk trata de um unico tema ou mistura varios?",
            "Informacao nas bordas: ha ideias cortadas entre dois chunks consecutivos?",
            "Impacto na recuperacao: os chunks recuperados realmente contem a resposta?",
            "Redundancia: com overlap alto, quanta informacao se repete entre chunks?",
        ],
    },
    # ------------------------------------------------------------------
    # METADATA
    # ------------------------------------------------------------------
    "metadata": {
        "stage": "metadata",
        "title": "Enriquecimento com Metadata",
        "description": (
            "A metadata e informacao adicional associada a cada chunk "
            "para melhorar a recuperacao e a organizacao. Pode incluir o "
            "titulo da secao, o nome do documento, a data, etiquetas "
            "tematicas ou a classificacao de sensibilidade. Uma boa metadata "
            "permite filtrar e priorizar resultados de forma precisa."
        ),
        "key_concepts": [
            {
                "title": "O que e metadata e por que importa",
                "explanation": (
                    "Metadata sao 'dados sobre os dados'. Em um sistema RAG, "
                    "cada chunk tem seu conteudo textual (o que e buscado "
                    "semanticamente) e sua metadata (o que permite filtrar, "
                    "ordenar e contextualizar). Sem metadata, a unica forma "
                    "de buscar e por similaridade de texto. Com metadata, voce pode "
                    "refinar a busca: 'somente no capitulo 3', 'somente documentos "
                    "de 2024', 'somente conteudo publico'."
                ),
            },
            {
                "title": "Metadata automatica vs. manual",
                "explanation": (
                    "A metadata automatica e gerada sem intervencao humana: "
                    "nome do arquivo, data de criacao, numero da pagina, "
                    "tamanho do chunk. A metadata manual e adicionada por um usuario: "
                    "etiquetas tematicas, classificacao de sensibilidade, anotacoes. "
                    "A automatica e escalavel, porem generica; a manual e "
                    "precisa, porem custosa de manter."
                ),
            },
            {
                "title": "Filtragem por metadata na recuperacao",
                "explanation": (
                    "Durante a busca, a metadata permite aplicar pre-filtros "
                    "antes da busca semantica. Por exemplo, se um usuario "
                    "so tem acesso a documentos publicos, voce pode filtrar por "
                    "sensibilidade antes de buscar. Isso melhora tanto a precisao "
                    "quanto a seguranca do sistema."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Metadata abundante (heavy)",
                "pros": [
                    "Mais opcoes de filtragem e facetamento",
                    "Melhor precisao na recuperacao",
                    "Facilita o controle de acesso e a governanca",
                    "Permite analytics sobre o conteudo indexado",
                ],
                "cons": [
                    "Maior custo de manutencao e atualizacao",
                    "Risco de metadata desatualizada ou incorreta",
                    "Aumenta a complexidade do pipeline de ingestao",
                    "Pode tornar a indexacao mais lenta se houver campos demais",
                ],
            },
            {
                "option": "Metadata minima",
                "pros": [
                    "Simples de implementar e manter",
                    "Menos pontos de falha",
                    "Pipeline de ingestao mais rapido",
                    "Menor custo de armazenamento",
                ],
                "cons": [
                    "Opcoes de filtragem limitadas",
                    "Nao permite controle de acesso granular",
                    "Dificil implementar buscas facetadas",
                    "Menor precisao na recuperacao",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Filtrar por secao do documento",
                "description": (
                    "Atribua metadata de secao aos chunks e depois filtre "
                    "a busca por secao. Observe como muda a precisao."
                ),
                "steps": [
                    "Processe um documento com chunking por cabecalhos para gerar metadata de secao",
                    "Faca uma busca sem filtros e observe os resultados",
                    "Repita a mesma busca filtrando por uma secao especifica",
                    "Compare a precisao: o filtro eliminou resultados irrelevantes?",
                ],
            },
            {
                "title": "Adicionar etiquetas personalizadas",
                "description": (
                    "Adicione etiquetas tematicas manuais a alguns chunks e "
                    "use essas etiquetas para filtrar resultados."
                ),
                "steps": [
                    "Selecione alguns chunks e atribua etiquetas tematicas a eles",
                    "Realize uma busca filtrando por uma etiqueta",
                    "Observe se os resultados sao mais relevantes do que sem filtro",
                    "Teste combinar filtros de metadata com busca semantica",
                ],
            },
            {
                "title": "Testar classificacao de sensibilidade",
                "description": (
                    "Classifique chunks por nivel de sensibilidade e simule "
                    "restricoes de acesso durante a recuperacao."
                ),
                "steps": [
                    "Classifique alguns chunks como 'confidencial' ou 'restrito'",
                    "Realize uma busca como usuario com acesso completo",
                    "Repita a busca simulando um usuario com acesso limitado",
                    "Verifique se os chunks restritos nao aparecem na segunda busca",
                ],
            },
        ],
        "what_to_observe": [
            "Precisao da filtragem: os filtros de metadata eliminam ruido sem perder resultados relevantes?",
            "Cobertura da metadata: todos os chunks possuem metadata util ou ha lacunas?",
            "Consistencia: a metadata automatica e coerente entre chunks do mesmo documento?",
            "Impacto na recuperacao: o quanto a precisao melhora ao usar filtros de metadata?",
        ],
    },
    # ------------------------------------------------------------------
    # INDEXING
    # ------------------------------------------------------------------
    "indexing": {
        "stage": "indexing",
        "title": "Indexacao e Embeddings",
        "description": (
            "A indexacao converte os chunks de texto em representacoes "
            "numericas (embeddings) e os armazena em um vector store que "
            "permite buscas por similaridade. E o passo que transforma texto "
            "legivel por humanos em vetores comparaveis por maquinas."
        ),
        "key_concepts": [
            {
                "title": "Embeddings: de texto a numeros",
                "explanation": (
                    "Um embedding e um vetor de numeros (por exemplo, 768 ou "
                    "1536 dimensoes) que representa o significado de um texto. "
                    "Textos com significados semelhantes produzem vetores proximos "
                    "no espaco vetorial. Isso permite buscar por significado "
                    "em vez de por coincidencia exata de palavras. A frase "
                    "'o gato dorme' ficara proxima de 'o felino descansa' mesmo "
                    "que nao compartilhem nenhuma palavra."
                ),
            },
            {
                "title": "Vector stores e busca por similaridade",
                "explanation": (
                    "Um vector store e um banco de dados otimizado para buscar "
                    "os vetores mais proximos a um vetor de consulta. Utiliza "
                    "algoritmos como HNSW ou IVF para realizar essa busca "
                    "de forma eficiente sem comparar contra todos os vetores. "
                    "A metrica mais comum e a cosine similarity, que mede "
                    "o angulo entre dois vetores ignorando sua magnitude."
                ),
            },
            {
                "title": "TF-IDF vs. embeddings neurais",
                "explanation": (
                    "TF-IDF e um metodo classico que representa textos como vetores "
                    "esparsos baseados na frequencia de palavras. E rapido e nao "
                    "requer GPU, mas nao captura sinonimos nem significado. Os "
                    "embeddings neurais (como os da OpenAI ou Sentence Transformers) "
                    "produzem vetores densos que capturam significado semantico, "
                    "porem sao mais custosos de calcular."
                ),
            },
            {
                "title": "Visualizacao 2D de embeddings",
                "explanation": (
                    "As visualizacoes 2D (usando t-SNE ou UMAP) projetam os "
                    "vetores de alta dimensao para 2 dimensoes, permitindo "
                    "visualiza-los em um grafico. Isso e util para identificar clusters "
                    "e padroes, POREM tem uma limitacao importante: a projecao "
                    "perde informacao. Dois pontos que aparecem proximos em 2D "
                    "podem nao estar tao proximos no espaco original, e vice-versa. "
                    "Use a visualizacao para intuicoes gerais, nao para "
                    "conclusoes precisas sobre distancias."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Embeddings neurais (semanticos)",
                "pros": [
                    "Capturam significado: sinonimos e parafrases funcionam",
                    "Lidam bem com consultas em linguagem natural",
                    "Funcionam entre idiomas com modelos multilingues",
                    "Representam nuances e contexto",
                ],
                "cons": [
                    "Requerem mais recursos computacionais (GPU ideal)",
                    "Possuem um limite de tokens por texto (ex.: 512 tokens)",
                    "Sao uma 'caixa-preta': dificil entender por que dois textos sao similares",
                    "Podem conter vieses do corpus de treinamento",
                ],
            },
            {
                "option": "TF-IDF (baseado em frequencia)",
                "pros": [
                    "Rapido e leve: nao requer GPU nem modelos pesados",
                    "Transparente: voce pode ver exatamente quais palavras contribuem para o score",
                    "Excelente para coincidencia exata de termos tecnicos",
                    "Nao possui limite de comprimento de texto",
                ],
                "cons": [
                    "Nao captura sinonimos: 'carro' e 'automovel' sao palavras distintas",
                    "Nao entende contexto nem ordem das palavras",
                    "Os vetores sao muito grandes (dimensao = tamanho do vocabulario)",
                    "Nao funciona bem com consultas em linguagem natural",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Indexar e visualizar embeddings",
                "description": (
                    "Indexe seu documento e observe a visualizacao 2D. Busque "
                    "padroes: chunks do mesmo tema devem aparecer juntos."
                ),
                "steps": [
                    "Processe um documento completo ate a etapa de indexacao",
                    "Observe a visualizacao 2D dos embeddings",
                    "Identifique clusters: correspondem a temas do documento?",
                    "Busque outliers: ha chunks que estao longe de todos os demais?",
                    "Lembre-se: a distancia 2D e aproximada, nao exata",
                ],
            },
            {
                "title": "Comparar TF-IDF vs embeddings semanticos",
                "description": (
                    "Se voce tiver ambos disponiveis, indexe com cada metodo e "
                    "compare como respondem a mesma consulta."
                ),
                "steps": [
                    "Indexe o documento com embeddings semanticos",
                    "Faca uma busca com uma frase natural: 'como funciona o processo'",
                    "Indexe o mesmo documento com TF-IDF",
                    "Repita a mesma busca e compare os resultados",
                    "Teste com uma busca usando termos exatos e compare novamente",
                ],
            },
        ],
        "what_to_observe": [
            "Clusters na visualizacao: os chunks tematicos se agrupam?",
            "Outliers: ha chunks isolados? Pode indicar conteudo atipico ou ruido",
            "Dimensionalidade: lembre-se de que voce esta vendo uma projecao 2D de centenas de dimensoes",
            "Diferencas TF-IDF vs semantico: que tipo de consultas funciona melhor com cada um?",
            "Tempo de indexacao: quanto demora com diferentes modelos de embedding?",
        ],
    },
    # ------------------------------------------------------------------
    # RETRIEVAL
    # ------------------------------------------------------------------
    "retrieval": {
        "stage": "retrieval",
        "title": "Recuperacao de Informacao",
        "description": (
            "A recuperacao e o momento em que o sistema busca os chunks "
            "mais relevantes para responder a uma pergunta. A estrategia de "
            "recuperacao, a quantidade de resultados (top_k) e os filtros "
            "aplicados determinam que informacao chega ao modelo generativo "
            "e, portanto, a qualidade da resposta final."
        ),
        "key_concepts": [
            {
                "title": "Estrategias de recuperacao",
                "explanation": (
                    "Existem varias estrategias: a busca vetorial (semantica) "
                    "encontra chunks por similaridade de significado; BM25 busca por "
                    "coincidencia de palavras-chave; a busca hibrida combina "
                    "ambas; e a busca filtrada aplica restricoes de metadata "
                    "antes ou depois da busca semantica. Cada uma tem "
                    "pontos fortes distintos."
                ),
            },
            {
                "title": "Scores de similaridade",
                "explanation": (
                    "Cada chunk recuperado possui um score que indica o quao relevante "
                    "ele e para a consulta. Na busca vetorial, geralmente e a cosine similarity "
                    "(0 a 1, onde 1 e identico). Um score alto nao garante "
                    "que o chunk contenha a resposta: apenas indica similaridade "
                    "semantica com a pergunta. E importante revisar os chunks, "
                    "nao apenas confiar nos scores."
                ),
            },
            {
                "title": "O parametro top_k",
                "explanation": (
                    "top_k determina quantos chunks sao recuperados. Um top_k baixo (3-5) "
                    "e mais preciso, mas pode perder informacao relevante. Um "
                    "top_k alto (10-20) recupera mais contexto, mas inclui chunks "
                    "menos relevantes que podem confundir o modelo generativo. "
                    "Alem disso, mais chunks significam mais tokens, o que aumenta o "
                    "custo e pode exceder a janela de contexto do LLM."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Busca vetorial (semantica)",
                "pros": [
                    "Encontra resultados semanticamente relevantes mesmo sem compartilhar palavras",
                    "Funciona bem com perguntas em linguagem natural",
                    "Lida com sinonimos e parafrases automaticamente",
                ],
                "cons": [
                    "Pode perder coincidencias exatas de termos tecnicos",
                    "Os scores podem ser enganosos: alta similaridade nao implica relevancia",
                    "Depende da qualidade do modelo de embedding",
                ],
            },
            {
                "option": "BM25 (busca por palavras-chave)",
                "pros": [
                    "Excelente para termos tecnicos, codigos e nomes proprios",
                    "Transparente: voce pode ver quais palavras contribuem para o score",
                    "Rapido e nao requer modelos de embedding",
                ],
                "cons": [
                    "Nao entende sinonimos: 'carro' e 'veiculo' sao distintos",
                    "Nao lida bem com perguntas em linguagem natural",
                    "Sensivel ao vocabulario exato do documento",
                ],
            },
            {
                "option": "Busca hibrida (vetorial + BM25)",
                "pros": [
                    "Combina o melhor dos dois mundos",
                    "Captura tanto similaridade semantica quanto coincidencia exata",
                    "Mais robusta diante de diferentes tipos de consulta",
                ],
                "cons": [
                    "Requer calibrar o peso relativo de cada componente",
                    "Maior complexidade de implementacao",
                    "Pode ser mais lenta do que uma unica estrategia",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar busca vetorial vs BM25",
                "description": (
                    "Faca a mesma pergunta com ambas as estrategias e compare "
                    "os chunks recuperados e seus scores."
                ),
                "steps": [
                    "Escolha uma pergunta que combine termos tecnicos com linguagem natural",
                    "Execute a busca com estrategia vetorial",
                    "Execute a mesma busca com BM25",
                    "Compare os resultados: sao os mesmos chunks? Na mesma ordem?",
                    "Identifique qual estrategia encontrou a informacao mais relevante",
                ],
            },
            {
                "title": "Adicionar filtros de metadata",
                "description": (
                    "Adicione filtros de metadata a busca e observe como "
                    "muda a precisao dos resultados."
                ),
                "steps": [
                    "Faca uma busca ampla sem filtros e anote os resultados",
                    "Adicione um filtro de metadata (ex.: secao, data, tipo)",
                    "Repita a mesma busca com o filtro ativado",
                    "Compare: o filtro eliminou ruido sem perder resultados relevantes?",
                ],
            },
            {
                "title": "Variar top_k e observar a queda de relevancia",
                "description": (
                    "Aumente top_k gradualmente e observe como a relevancia "
                    "dos resultados diminui a medida que voce se afasta dos "
                    "melhores chunks."
                ),
                "steps": [
                    "Configure top_k em 3 e execute uma busca",
                    "Revise a relevancia de cada chunk: todos sao uteis?",
                    "Aumente top_k para 5, depois para 10",
                    "Observe a partir de qual posicao os chunks deixam de ser relevantes",
                    "Note como os scores caem: ha um 'corte' natural de relevancia?",
                ],
            },
        ],
        "what_to_observe": [
            "Distribuicao de scores: ha um corte claro entre chunks relevantes e irrelevantes?",
            "Relevancia real vs score: um score alto sempre corresponde a um chunk util?",
            "Falsos positivos: chunks com score alto mas conteudo irrelevante para a pergunta",
            "Cobertura: a resposta completa esta nos chunks recuperados ou falta informacao?",
            "Efeito do top_k: a partir de qual valor os resultados adicionais sao apenas ruido?",
        ],
    },
    # ------------------------------------------------------------------
    # GENERATION
    # ------------------------------------------------------------------
    "generation": {
        "stage": "generation",
        "title": "Geracao de Respostas",
        "description": (
            "A geracao e a etapa final do pipeline RAG: os chunks "
            "recuperados sao utilizados para construir um prompt com o contexto e a "
            "pergunta do usuario, que e enviado a um modelo de linguagem (LLM) "
            "para gerar uma resposta fundamentada no conteudo recuperado."
        ),
        "key_concepts": [
            {
                "title": "O processo RAG completo: contexto + pergunta = resposta",
                "explanation": (
                    "O modelo generativo recebe um prompt que inclui: (1) os "
                    "chunks recuperados como contexto, (2) a pergunta do usuario, "
                    "e (3) instrucoes sobre como responder. O modelo usa o "
                    "contexto para fundamentar sua resposta, reduzindo as "
                    "alucinacoes em comparacao com responder sem contexto."
                ),
            },
            {
                "title": "Grounding e alucinacoes",
                "explanation": (
                    "O 'grounding' (ancoragem) significa que a resposta esta "
                    "baseada na informacao fornecida no contexto, e nao "
                    "no conhecimento geral do modelo. Uma alucinacao "
                    "ocorre quando o modelo gera informacao que nao esta no "
                    "contexto e que pode estar incorreta. O design do "
                    "prompt e a qualidade dos chunks recuperados sao os "
                    "principais fatores para minimizar alucinacoes."
                ),
            },
            {
                "title": "Engenharia de prompts para RAG",
                "explanation": (
                    "O prompt que envolve o contexto e a pergunta e crucial. "
                    "Um bom prompt instrui o modelo a: responder somente com "
                    "informacao do contexto, indicar quando nao tem informacao "
                    "suficiente, citar as fontes e manter um tom adequado. "
                    "Pequenas mudancas no prompt podem produzir grandes "
                    "diferencas na qualidade das respostas."
                ),
            },
            {
                "title": "Impacto da selecao de chunks",
                "explanation": (
                    "A qualidade da resposta depende diretamente dos "
                    "chunks selecionados. Se os chunks nao contem a resposta, "
                    "o modelo nao consegue inventa-la corretamente (ou, se o fizer, "
                    "sera uma alucinacao). Se os chunks contem informacao "
                    "irrelevante demais, a resposta pode ficar difusa ou "
                    "perder o foco. Todo o pipeline anterior culmina aqui."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Contexto amplo (muitos chunks)",
                "pros": [
                    "Maior probabilidade de incluir toda a informacao necessaria",
                    "O modelo pode sintetizar informacao de multiplas fontes",
                    "Reduz o risco de perder detalhes importantes",
                ],
                "cons": [
                    "Maior custo pelo consumo de tokens",
                    "O modelo pode perder o foco com tanta informacao",
                    "Pode exceder a janela de contexto do LLM",
                    "Chunks irrelevantes podem introduzir ruido na resposta",
                ],
            },
            {
                "option": "Contexto reduzido (poucos chunks selecionados)",
                "pros": [
                    "Respostas mais focadas e concisas",
                    "Menor custo com menos tokens",
                    "Menor risco de o modelo se distrair com informacao irrelevante",
                ],
                "cons": [
                    "Risco de perder informacao relevante que nao foi recuperada",
                    "O modelo pode nao ter contexto suficiente para responder completamente",
                    "Respostas podem ficar incompletas se a informacao estiver distribuida",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Comparar respostas com diferentes estrategias de recuperacao",
                "description": (
                    "Use a mesma pergunta, mas altere a estrategia de "
                    "recuperacao para ver como isso afeta a resposta gerada."
                ),
                "steps": [
                    "Escolha uma pergunta que exija informacao especifica do documento",
                    "Gere uma resposta usando busca vetorial com top_k=3",
                    "Gere outra resposta com BM25 e top_k=3",
                    "Gere uma terceira com busca hibrida",
                    "Compare as tres respostas: qual e mais precisa? Qual alucina mais?",
                ],
            },
            {
                "title": "Detectar alucinacoes",
                "description": (
                    "Faca uma pergunta cuja resposta NAO esteja no documento "
                    "e observe se o modelo alucina ou reconhece que nao tem "
                    "a informacao."
                ),
                "steps": [
                    "Formule uma pergunta sobre um tema que nao aparece no seu documento",
                    "Gere a resposta e revise-a cuidadosamente",
                    "Verifique: o modelo indicou que nao tem a informacao?",
                    "Ou inventou uma resposta plausivel mas incorreta?",
                    "Teste com diferentes prompts para ver qual lida melhor com essa situacao",
                ],
            },
        ],
        "what_to_observe": [
            "Atribuicao de fontes: a resposta indica de onde veio a informacao?",
            "Precisao factual: a resposta e coerente com o conteudo dos chunks?",
            "Alucinacoes: ha informacao na resposta que nao esta em nenhum chunk?",
            "Completude: a resposta aborda todos os aspectos da pergunta?",
            "Efeito do prompt: como a resposta muda ao modificar as instrucoes do prompt?",
        ],
    },
    # ------------------------------------------------------------------
    # SENSITIVITY
    # ------------------------------------------------------------------
    "sensitivity": {
        "stage": "sensitivity",
        "title": "Classificacao de Sensibilidade",
        "description": (
            "A classificacao de sensibilidade atribui um nivel de confidencialidade "
            "a cada chunk de conteudo. Isso permite implementar controle de acesso "
            "durante a recuperacao, garantindo que os usuarios vejam apenas "
            "informacoes para as quais possuem autorizacao."
        ),
        "key_concepts": [
            {
                "title": "O que e a classificacao de sensibilidade",
                "explanation": (
                    "E o processo de rotular cada fragmento de texto com um "
                    "nivel de confidencialidade. Isso pode ser feito manualmente "
                    "(um humano revisa e classifica) ou automaticamente (um modelo "
                    "detecta padroes como numeros de identificacao, dados "
                    "financeiros ou informacoes pessoais)."
                ),
            },
            {
                "title": "Niveis de sensibilidade",
                "explanation": (
                    "Os niveis tipicos sao: Publico (qualquer pessoa pode ver), "
                    "Interno (somente colaboradores), Confidencial (acesso restrito), "
                    "Restrito (somente pessoas autorizadas) e PII (informacao "
                    "pessoal identificavel que requer protecao legal). Cada "
                    "organizacao pode definir seus proprios niveis conforme suas "
                    "politicas de seguranca."
                ),
            },
            {
                "title": "Sensibilidade e filtragem na recuperacao",
                "explanation": (
                    "Durante a recuperacao, o sistema pode filtrar chunks "
                    "conforme o nivel de acesso do usuario. Um usuario com acesso "
                    "'interno' nao deveria ver chunks classificados como "
                    "'confidencial' ou 'restrito'. Essa filtragem e aplicada "
                    "ANTES da busca semantica para evitar vazamentos de "
                    "informacao ate mesmo no nivel de scores."
                ),
            },
        ],
        "pros_cons": [
            {
                "option": "Classificacao estrita (conservadora)",
                "pros": [
                    "Minimiza o risco de vazamento de informacao sensivel",
                    "Cumpre regulamentacoes de privacidade (LGPD, GDPR, etc.)",
                    "Gera confianca no sistema",
                ],
                "cons": [
                    "Pode sobre-classificar e restringir conteudo desnecessariamente",
                    "Reduz a quantidade de informacao disponivel para a recuperacao",
                    "Maior carga operacional para gerenciar as classificacoes",
                ],
            },
            {
                "option": "Classificacao permissiva",
                "pros": [
                    "Mais conteudo disponivel para a recuperacao",
                    "Menor carga operacional",
                    "Respostas mais completas ao ter acesso a mais informacao",
                ],
                "cons": [
                    "Maior risco de expor informacao sensivel",
                    "Pode descumprir regulamentacoes de privacidade",
                    "Dificil de justificar perante auditorias de seguranca",
                ],
            },
        ],
        "experiments": [
            {
                "title": "Classificar e filtrar por sensibilidade",
                "description": (
                    "Classifique alguns chunks como confidenciais e observe "
                    "como o sistema os trata durante a recuperacao."
                ),
                "steps": [
                    "Selecione chunks que contenham informacao sensivel (nomes, dados, etc.)",
                    "Classifique esses chunks como 'confidencial' ou 'restrito'",
                    "Realize uma busca como usuario com acesso completo e anote os resultados",
                    "Repita como usuario com acesso limitado (ex.: somente 'publico')",
                    "Verifique se os chunks confidenciais nao aparecem na segunda busca",
                ],
            },
            {
                "title": "Detectar PII automaticamente",
                "description": (
                    "Teste a deteccao automatica de informacao pessoal "
                    "identificavel e verifique sua precisao."
                ),
                "steps": [
                    "Faca upload de um documento que contenha nomes, emails ou telefones",
                    "Execute a classificacao automatica de PII",
                    "Revise quais chunks foram marcados e se a deteccao foi correta",
                    "Busque falsos positivos (chunks marcados que nao contem PII)",
                    "Busque falsos negativos (PII nao detectado)",
                ],
            },
        ],
        "what_to_observe": [
            "Chunks filtrados: os chunks restritos sao excluidos corretamente conforme o nivel de acesso?",
            "Simulacao de controle de acesso: o sistema se comporta de forma diferente conforme o perfil do usuario?",
            "Precisao da classificacao automatica: quantos falsos positivos e negativos existem?",
            "Impacto na cobertura: quanta informacao se perde ao aplicar filtros de sensibilidade?",
            "Consistencia: chunks similares recebem a mesma classificacao?",
        ],
    },
}


def get_educational_content(stage: str) -> dict:
    """Retorna o conteudo educativo para uma etapa do pipeline.

    Args:
        stage: Identificador da etapa. Valores validos:
            extraction, preprocessing, chunking, metadata,
            indexing, retrieval, generation, sensitivity.

    Returns:
        Dicionario com o conteudo educativo estruturado.
        Se a etapa nao existir, retorna um dict com informacao
        basica indicando que o conteudo nao esta disponivel.
    """
    content = PT_CONTENT.get(stage)
    if content is not None:
        return content

    return {
        "stage": stage,
        "title": f"Etapa: {stage}",
        "description": (
            f"O conteudo educativo para a etapa '{stage}' ainda nao esta "
            "disponivel. As etapas disponiveis sao: "
            + ", ".join(sorted(PT_CONTENT.keys()))
            + "."
        ),
        "key_concepts": [],
        "pros_cons": [],
        "experiments": [],
        "what_to_observe": [],
    }


def get_all_stages() -> list[str]:
    """Retorna a lista de todas as etapas disponiveis em ordem logica."""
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


def get_all_educational_content() -> dict[str, dict]:
    """Retorna todo o conteudo educativo indexado por etapa."""
    return {stage: get_educational_content(stage) for stage in get_all_stages()}
