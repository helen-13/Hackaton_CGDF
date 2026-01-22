## Detecção automática de dados pessoais em pedidos de informação (Hackaton CGDF)

Este projeto implementa um **modelo simples em Python** para **identificar automaticamente dados pessoais** em pedidos de acesso à informação que **deveriam ser sigilosos**, mas foram marcados como públicos.

O foco é detectar, em textos de pedidos:

- **CPF**
- **E-mail**
- **Possíveis nomes de pessoas físicas** (via NLP com spaCy em português)

O repositório foi pensado para ser usado em cenários como o da CGDF, para varrer pedidos publicados como públicos e sinalizar automaticamente aqueles que aparentam conter dados pessoais.

---

### 1. Estrutura do projeto

- **`detector/`**
  - **`__init__.py`**: expõe a API pública do pacote.
  - **`personal_data_detector.py`**: implementação do detector de dados pessoais.
- **`scripts/`**
  - **`analyze_requests.py`**: script de linha de comando para analisar arquivos texto.
- **`requirements.txt`**: dependências Python.
- **`README.md`**: este arquivo, com documentação detalhada.

---

### 2. Tecnologias, modelos e bibliotecas utilizadas

- **Linguagem**: Python 3.10+ (testado em Windows 10).

- **Bibliotecas principais**
  - **spaCy** (`spacy`):
    - Biblioteca de NLP moderna, rápida e extensível.
    - Utilizada para **Reconhecimento de Entidades Nomeadas (NER)** em português.
    - Identifica entidades do tipo **pessoa**, que são usadas como proxies para **nomes de pessoas físicas**.
  - **Biblioteca padrão do Python**:
    - `re` para expressões regulares (detecção de **CPF** e **e-mail**).
    - `dataclasses`, `typing`, `argparse`, `json`, `pathlib` para modelagem dos dados, tipos e CLI.

- **Modelos de linguagem (spaCy)**
  - Recomenda-se usar:
    - **`pt_core_news_md`** (médio) – melhor qualidade de NER.
    - Ou, se preferir algo mais leve: **`pt_core_news_sm`**.
  - Esses modelos **não vêm automaticamente** com o `pip install spacy`; é necessário baixar com:

```bash
python -m spacy download pt_core_news_md
```

Se quiser usar o modelo pequeno:

```bash
python -m spacy download pt_core_news_sm
```

No código, por padrão, tentamos carregar `pt_core_news_md`. Se o modelo não estiver disponível, a parte de NER (nomes) será desativada automaticamente, mas a detecção de **CPF** e **e-mail** continuará funcionando.

---

### 3. Instalação

#### 3.1. Clonar o repositório

No GitHub, este projeto está em:  
`https://github.com/helen-13/Hackaton_CGDF`  
([repositório público Hackaton_CGDF](https://github.com/helen-13/Hackaton_CGDF))

No seu computador:

```bash
git clone https://github.com/helen-13/Hackaton_CGDF.git
cd Hackaton_CGDF
```

#### 3.2. Criar um ambiente virtual (opcional, mas recomendado)

No Windows (PowerShell):

```bash
python -m venv .venv
.venv\Scripts\activate
```

No Linux/macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

#### 3.3. Instalar dependências

```bash
pip install -r requirements.txt
```

#### 3.4. Baixar o modelo spaCy em português

Recomendado (modelo médio, melhor NER):

```bash
python -m spacy download pt_core_news_md
```

Se quiser mudar para o modelo pequeno, basta ajustar o parâmetro `spacy_model` no código (ver seção 5).

---

### 4. Lógica do modelo de detecção

O núcleo do projeto está em `detector/personal_data_detector.py`, na classe **`PersonalDataDetector`**.

- **Entrada**: texto livre (por exemplo, corpo do pedido de informação).
- **Saída**: lista de ocorrências de dados pessoais, cada uma com:
  - **tipo** (`CPF`, `EMAIL`, `NOME_PESSOA`)
  - **valor** (string encontrada)
  - **posição inicial e final** no texto
  - **metadados** (quando aplicável)

#### 4.1. Detecção de CPF

- Usa a expressão regular:

```text
\b(\d{3}\.?\d{3}\.?\d{3}-?\d{2})\b
```

- Aceita formatos:
  - `123.456.789-09`
  - `12345678909`
- Após encontrar um padrão compatível:
  - Remove todos os caracteres não numéricos.
  - Verifica se há **11 dígitos** e se não são todos iguais (ex.: `11111111111`).
  - Calcula os **dois dígitos verificadores** usando o algoritmo oficial de CPF.
  - Só são retornados CPFs **válidos**.

Isso reduz bastante falsos positivos, pois sequências aleatórias de 11 dígitos não passam na validação.

#### 4.2. Detecção de e-mail

- Usa uma expressão regular clássica para e-mails:

```text
\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b
```

- Detecta e-mails em formatos comuns, por exemplo:
  - `joao.silva@gmail.com`
  - `servidor@orgao.df.gov.br`

#### 4.3. Detecção de nomes de pessoas (NER com spaCy)

- Se o spaCy estiver instalado **e** o modelo português carregado com sucesso:
  - O texto é processado por `nlp(texto)`.
  - Todas as entidades (`doc.ents`) são percorridas.
  - Selecionamos entidades com rótulo **`PER`** ou **`PERSON`** (dependendo do modelo).
  - Cada entidade encontrada é retornada como tipo **`NOME_PESSOA`**.
- Metadados incluem o nome do modelo spaCy utilizado.

Essa detecção não é perfeita (pode haver falsos positivos/negativos), mas ajuda a sinalizar prováveis nomes de pessoas físicas em pedidos públicos.

#### 4.4. Agregação e ordenação

- A função pública **`detectar(texto: str)`**:
  - Executa as três estratégias: CPF, e-mail e nomes.
  - Junta todos os resultados em uma única lista.
  - Ordena por posição de início no texto.

- A função **`detectar_por_linhas(linhas: list[str])`**:
  - Aplica `detectar` linha a linha.
  - Devolve uma lista de dicionários com:
    - `indice_linha`
    - `texto` original
    - `detecoes` (lista de dicionários com tipo, valor, posições e metadados).

---

### 5. API em Python (uso programático)

Exemplo mínimo de uso da API:

```python
from detector import PersonalDataDetector

texto = """
Requeiro informações sobre o processo X.
Meu CPF é 123.456.789-09 e meu e-mail é joao.silva@example.com.
Assinado, João da Silva.
"""

detector = PersonalDataDetector(use_spacy=True)  # tenta usar pt_core_news_md
resultados = detector.detectar(texto)

for r in resultados:
    print(r.tipo, r.valor, r.inicio, r.fim, r.metadados)
```

Se você quiser forçar um modelo específico do spaCy:

```python
detector = PersonalDataDetector(use_spacy=True, spacy_model="pt_core_news_sm")
```

Se quiser apenas CPF e e-mail (sem NER de nomes):

```python
detector = PersonalDataDetector(use_spacy=False)
```

---

### 6. Uso via linha de comando

O script `scripts/analyze_requests.py` permite analisar um arquivo texto simples, em que **cada linha** representa um pedido de informação.

#### 6.1. Arquivo de entrada

- Formato esperado: **UTF-8**, um pedido por linha.
- Exemplo (`pedidos.txt`):

```text
Solicito cópia integral do processo 123, referente a João da Silva, CPF 123.456.789-09.
Gostaria de saber a situação do protocolo 456. Meu e-mail é maria.souza@example.com.
```

#### 6.2. Comando básico

Estando na raiz do projeto:

```bash
python -m scripts.analyze_requests --input pedidos.txt
```

Esse comando:

- Carrega o arquivo `pedidos.txt`.
- Analisa linha a linha.
- Imprime no **stdout** um JSON estruturado com as detecções.

#### 6.3. Salvando o resultado em arquivo JSON

```bash
python -m scripts.analyze_requests --input pedidos.txt --output resultado.json
```

- O arquivo `resultado.json` conterá uma lista de objetos, um por linha/pedido:
  - `indice_linha`
  - `texto`
  - `detecoes` (lista com tipo, valor, posições e metadados).

#### 6.4. Desabilitando spaCy (somente CPF e e-mail)

Se você não quiser usar o modelo de NER (por desempenho, por exemplo):

```bash
python -m scripts.analyze_requests --input pedidos.txt --no-spacy
```

---

### 7. Possíveis evoluções

- **Integração com bases de pedidos reais** (por exemplo, exportações CSV/JSON da plataforma de pedidos).
- **Classificador binário** (pedido deve ser público vs. sigiloso) treinado com base nas detecções de dados pessoais + outros atributos.
- **Máscara automática** (ex.: substituir CPFs e e-mails detectados por `***` em versões públicas).
- **Melhorias no NER** com modelos customizados treinados para o domínio CGDF.

---

### 8. Como subir para o GitHub

Se o repositório `Hackaton_CGDF` já existir em branco no GitHub (como em  
[https://github.com/helen-13/Hackaton_CGDF](https://github.com/helen-13/Hackaton_CGDF)):

```bash
git add .
git commit -m "Implementa detector de dados pessoais (CPF, e-mail, nomes) para pedidos de informação"
git push origin main
```

Ou, se o branch principal for `master`:

```bash
git push origin master
```

Depois disso, o código estará disponível publicamente no repositório indicado para o hackaton.


