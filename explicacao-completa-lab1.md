# Explicação Completa — Lab 1: System Profiling and Modeling (OC 2026/27)

---

## 0. Visão Geral do Projeto

Este trabalho é da cadeira de **Organização de Computadores** (IST). O tema central é **caches de memória**: como é que o padrão de acessos à memória afeta o desempenho de um programa.

O projeto tem **3 exercícios**, cada um com uma abordagem diferente para estudar caches:

| Exercício | O que faz | Ferramenta |
|-----------|-----------|------------|
| **E1** — Timing | Mede o **tempo** de execução variando tamanho do array e stride | Programa C + `clock_gettime` |
| **E2** — Hardware Counters | Conta **cache misses reais** com contadores de hardware | Programa C + biblioteca **PAPI** |
| **E3** — Simulador Ripes | Configura caches num **simulador RISC-V** e compara resultados | Ripes (GUI) + assembly RISC-V |

> [!IMPORTANT]
> A ideia é: primeiro inferes propriedades da cache a partir de tempo (E1), depois confirmas com contadores de hardware (E2), e finalmente exploras parâmetros de cache num ambiente controlado (E3).

---

## 1. Conceitos Fundamentais (o que precisas de saber antes de começar)

### 1.1 O que é uma cache?

A cache é uma memória pequena e rápida entre o processador e a RAM. Existe uma hierarquia:
- **L1** — mais rápida, mais pequena (tipicamente 32–64 KiB)
- **L2** — maior, mais lenta (tipicamente 256 KiB – 1 MiB)
- **L3** — ainda maior, ainda mais lenta
- **RAM** — a mais lenta de todas

Quando o processador precisa de um dado, procura primeiro na L1. Se não encontra (**cache miss**), vai à L2. Se também falha, vai à L3, e por fim à RAM. Um miss é muito mais lento que um hit.

### 1.2 Localidade temporal e espacial

- **Localidade temporal**: Se acedeste a um endereço recentemente, provavelmente vais aceder de novo em breve. A cache guarda dados recentes para aproveitar isto.
- **Localidade espacial**: Se acedeste ao endereço X, provavelmente vais aceder a X+1, X+2, etc. Por isso a cache traz um **bloco inteiro** (chamado **cache line**) de cada vez (tipicamente 64 bytes).

### 1.3 Array size vs. stride — a chave do experimento

Imagina um array grande. O programa percorre-o repetidamente, tocando em posições espaçadas pelo **stride**:

```
stride = 4:  posições 0, 4, 8, 12, 16, ...
stride = 64: posições 0, 64, 128, 192, ...
```

- **Array size** (tamanho do array): Controla quanta memória está "em jogo". Se o array cabe na L1, tudo é rápido. Se excede a L1, começam os misses → fica mais lento.
- **Stride**: Controla a localidade espacial. Se stride = 1 byte, cada cache line (de 64 bytes) é bem aproveitada (64 acessos por linha). Se stride = 64, cada cache line só é usada uma vez → menos reaproveitamento.

### 1.4 Como identificar parâmetros da cache nos gráficos

```
Capacidade da L1:
- Quando o array é pequeno (cabe na L1), o tempo/miss é baixo.
- Quando o array ultrapassa a capacidade da L1, o tempo/miss sobe.
- A "transição" entre curvas baixas e altas indica a capacidade.

Tamanho da cache line:
- Para um array que NÃO cabe na L1 (mas cabe na L2), varia o stride.
- Se stride < cache_line_size, vários acessos usam a mesma linha → menos misses.
- Se stride ≥ cache_line_size, cada acesso toca uma linha diferente → plateau.
- A mudança de comportamento indica o tamanho da cache line.
```

---

## 2. Exercício 1 — Explorar Caches via Tempo (`e1/`)

### 2.1 O que é pedido

1. Correr o benchmark com os parâmetros por omissão (array de 4 KiB a 1 MiB)
2. **Responder às perguntas a) a f)** no documento de resposta

### 2.2 As perguntas em detalhe

#### a) Identificação da máquina
Anotar: modelo do processador, SO, versão do compilador, opções de compilação (`-O2 -std=gnu11 -Wall -Wextra`).

#### b) Tabela de offsets para array de 16 KiB

Para um array de 16384 bytes:

| Stride | Primeiros 4 offsets (bytes) | Updates por passagem |
|--------|---------------------------|---------------------|
| 1      | 0, 1, 2, 3                | 16384               |
| 32     | 0, 32, 64, 96             | 512                 |
| 64     | 0, 64, 128, 192           | 256                 |

**Como calcular**: offsets = `0, stride, 2×stride, 3×stride`. Updates/pass = `16384 / stride`.

#### c) Estimar capacidade da L1
- Incluir o gráfico `cache_time.png`
- Olhar para o gráfico: as curvas dos arrays pequenos (que cabem na L1) ficam baixas; quando o array ultrapassa a L1, a curva sobe
- Dar um valor ou intervalo em KiB (ex: "entre 32 e 64 KiB")
- **Justificar** referenciando tamanhos de array específicos e tempos concretos da tabela

#### d) Investigar a L2
- Alterar `WORKING_SET_MIN` e `WORKING_SET_MAX` no ficheiro [cache_profile.c](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e1/cache_profile.c)
- Mínimo: ~2× a estimativa da L1, arredondado para potência de 2
- Máximo: 64 MiB
- **Guardar** os resultados originais antes de re-correr!
- Procurar outra transição (subida de tempo) → indica capacidade da L2

#### e) Estimar o tamanho da cache line
- Escolher um array que **não cabe na L1 mas cabe na L2**
- Olhar para a curva desse array: ao aumentar o stride, a certa altura o tempo sobe e depois estabiliza
- O stride em que ocorre a mudança ≈ tamanho da cache line (tipicamente 64 bytes)

#### f) (Está implícita: incluir ficheiros)
Submeter: `results.csv`, `cache_table.md`, `cache_time.png` em diretórios `L1/` e `L2/`.

### 2.3 Ficheiros do esqueleto de E1

#### [cache_profile.c](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e1/cache_profile.c) — O programa principal

```
Linha 6-9: Constantes configuráveis
  WORKING_SET_MIN = 4 KiB    ← tamanho mínimo do array a testar
  WORKING_SET_MAX = 1 MiB    ← tamanho máximo do array a testar
  N_SAMPLES = 10             ← número de amostras por par (size, stride)
  TARGET_UPDATES = 256K      ← mínimo de updates para medir tempo fiável
```

**Fluxo do programa:**

1. **Aloca** um array de `WORKING_SET_MAX` bytes (linha 21)
2. **Loop externo** (linha 30): itera por cada `working_set_size` (4K, 8K, 16K, ..., 1M) — dobra em cada iteração
3. **Loop do stride** (linha 35): para cada tamanho, testa strides de 1, 2, 4, ..., até `size/2`
4. **Calcula repetições** (linhas 36-39): garante que há updates suficientes (≥ TARGET_UPDATES) para medição fiável
5. **Para cada sample** (linha 41):
   - **Warm-up** (linha 43-45): 1 passagem não cronometrada para "aquecer" a cache
   - **Medição** (linhas 47-58): cronometra múltiplas passagens com `clock_gettime(CLOCK_PROCESS_CPUTIME_ID)` — mede tempo de CPU, não wall-clock
   - **Operação** (linha 55): `array[index] = array[index] + 1` — leitura + escrita de 1 byte
6. **Calcula** `ns_per_update = elapsed_ns / n_iterations` e escreve para stdout em CSV

> [!NOTE]
> `CLOCK_PROCESS_CPUTIME_ID` mede tempo de CPU do processo (exclui tempo em que o processo está parado/suspenso). É mais estável que wall-clock.

#### [Makefile](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e1/Makefile)

- Compila `cache_profile.c` com `gcc -O2 -std=gnu11 -Wall -Wextra`
- `-O2`: otimização moderada (importante: o compilador pode otimizar coisas demais com `-O3`)
- Targets: `make` (compila), `make run` (corre e gera CSV), `make plots` (gera tabela + gráfico), `make clean`

#### [run](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e1/run) — Script bash

Sequência automática:
1. Verifica que `make` e `python3` existem
2. `make` — compila
3. `make run` — corre benchmark → `results.csv`
4. `make plots` — cria `cache_table.md` + `cache_time.png`

#### [plot_results.py](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e1/plot_results.py) — Script Python de visualização

1. Lê `results.csv`
2. Agrupa os samples por (working_set_size, stride)
3. Calcula mediana, mínimo e máximo de `ns_per_update`
4. Gera `cache_table.md` — tabela formatada em Markdown
5. Se `--plot`, gera `cache_time.png`:
   - Eixo X: stride (escala log base 2)
   - Eixo Y: mediana de ns/update
   - Uma curva por tamanho de array (na legenda)

---

## 3. Exercício 2 — Cache Misses com Contadores de Hardware (`e2/`)

### 3.1 O que é pedido

Em vez de medir **tempo**, mede-se o **número real de cache misses** usando a biblioteca PAPI (Performance Application Programming Interface), que acede aos contadores de hardware do processador.

### 3.2 Setup

1. Compilar PAPI localmente:
   ```bash
   cd e2/papi-7.2.0/src
   bash configure
   make -j4
   ```
2. Verificar eventos disponíveis:
   ```bash
   ./utils/papi_avail -e PAPI_L1_DCM    # L1 data cache misses
   ./utils/papi_avail -e PAPI_L2_DCM    # L2 data cache misses
   ```

### 3.3 As perguntas

#### a) Identificação (como E1, mais os eventos usados)

#### b) Experiência L1
- Correr: `bash run L1 PAPI_L1_DCM`
- Incluir `cache_misses.png`
- Estimar capacidade L1 (agora usando contagem de misses em vez de tempo)
- Se o range por omissão (4K–1M) não cobre a transição, ajustar `WORKING_SET_MIN`/`WORKING_SET_MAX` em [cm1.c](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/programs/cm1/cm1.c)

#### c) Experiência L2
- Alterar range em `cm1.c` (ex: 64K–64M)
- Correr: `bash run L2 PAPI_L2_DCM`
- Se falha, usar evento nativo alternativo: `bash run L2 'L2_RQSTS:DEMAND_DATA_RD_MISS'`
- Incluir gráfico, estimar capacidade L2

#### d) Estimar tamanho da cache line
- Escolher array entre L1 e L2
- Analisar como os misses variam com o stride

#### e) Justificação e comparação com E1
- Comparar as estimativas dos 2 exercícios
- Os contadores de hardware tornaram as transições mais claras?

### 3.4 Ficheiros do esqueleto de E2

#### [cm1.c](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/programs/cm1/cm1.c) — O programa principal (com PAPI)

**Diferenças em relação ao `cache_profile.c` (E1):**

| Aspeto | E1 (`cache_profile.c`) | E2 (`cm1.c`) |
|--------|----------------------|-------------|
| O que mede | Tempo (`clock_gettime`) | Cache misses (PAPI) |
| Tipo do array | `uint8_t *` com `calloc` | `volatile uint8_t *` com `posix_memalign` |
| Amostras | 10 | 5 |
| Target updates | 256K | 1M (2²⁰) |
| Passes mínimas | N/A | 4 |
| Evento | N/A | `PAPI_L1_DCM` (configurável) |

**Fluxo detalhado:**

1. **Inicializa PAPI** (linha 87): `PAPI_library_init` — conecta à interface de contadores
2. **Configura domínio** (linha 95): `PAPI_set_domain(PAPI_DOM_USER)` — conta apenas eventos em user-space (exclui kernel)
3. **Resolve evento** (linhas 96-104): converte o nome (ex: `"PAPI_L1_DCM"`) num código numérico e verifica disponibilidade
4. **Cria event set** (linhas 106-109): regista o evento a contar
5. **Aloca memória** (linhas 115-122):
   - `posix_memalign` — alinhado a 4096 bytes (tamanho de página)
   - `memset` para zero — toca todas as páginas para evitar page faults durante medição
   - `volatile` — impede o compilador de otimizar os acessos ao array
6. **Loop de medição** (linhas 130-163): igual ao E1 em estrutura, mas:
   - `update_array()` é uma **função separada** marcada `noinline` (linha 59) — isola o código medido
   - Antes de medir: `PAPI_start(EventSet)` — reinicia e inicia contadores
   - Depois: `PAPI_stop(EventSet, values)` — pára e lê o valor
   - Calcula `events_per_update = events / updates`
7. **Cleanup** (linhas 166-169): liberta recursos PAPI

> [!TIP]
> O `volatile` no array garante que o compilador não elimina nem reordena os acessos de leitura/escrita. Sem isto, `-O2` poderia otimizar o loop inteiro!

> [!WARNING]
> `events_per_update` **NÃO é necessariamente** uma probabilidade entre 0 e 1. Cada update faz read + write, e o evento pode contar ambas as direções. Interpreta segundo a definição do evento específico.

#### [run](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/programs/cm1/run) (script de E2)

Mais sofisticado que o de E1:
1. Recebe 2 argumentos: diretório de output (ex: `L1`) e nome do evento PAPI
2. Cria diretório temporário (`mktemp`)
3. Grava info da plataforma (`uname`, `lscpu`, versões)
4. Compila `cm1` → corre → grava CSV
5. Deteta se o evento é preset (PAPI_*) ou native e chama a ferramenta certa para gravar descrição em `event_details.txt`
6. Corre `plot_results.py` para gerar tabela + gráfico
7. Move ficheiros para o diretório final

#### [plot_results.py](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/programs/cm1/plot_results.py) (de E2)

Similar ao de E1, mas:
- Valida rigorosamente o CSV (verifica colunas, potências de 2, contagens de samples)
- Gera `cache_misses.png` (em vez de `cache_time.png`)
- Eixo Y: "events per update" em vez de "ns/update"
- `ylim(bottom=0)` para mostrar claramente as transições

#### [Makefile](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/programs/cm1/Makefile) (de E2)

- Liga contra `libpapi.a` (biblioteca PAPI compilada localmente)
- Inclui headers do PAPI com `-I$(PAPI_DIR)`
- Liga com `-ldl -lpthread` (dependências do PAPI)

---

## 4. Exercício 3 — Design de Cache no Simulador Ripes (`e3/`)

### 4.1 O que é pedido

Usar o simulador **Ripes** (GUI de simulação RISC-V) para explorar como diferentes configurações de data cache afetam os hits, misses e writebacks de um **programa fixo** em assembly RISC-V.

### 4.2 O Workload — código C equivalente

```c
#define MAGICNUMBER 64
#define MAGICNUMBER2 3
int a[64], b[64], c[64], d[64 * 3];  // d tem 192 elementos

// Loop 1: Inicialização
for (i = 0; i < 64; i++) {
    a[i] = 123;       // escrita sequencial
    b[i] = 234;       // escrita sequencial
    c[i] = 345;       // escrita sequencial
    d[i * 3] = 456;   // escrita com stride de 3 (12 bytes)
}

// Loop 2: Leitura + escrita
for (i = 0; i < 64; i++) {
    a[i] = b[i] + 567;           // lê b, escreve a
    c[i] = d[i * 3] + 678;       // lê d (stride 3), escreve c
}
```

**Tamanho dos arrays (4 bytes/int):**
| Array | Elementos | Bytes | Offset no buffer |
|-------|-----------|-------|-----------------|
| a     | 64        | 256   | 0               |
| b     | 64        | 256   | 256             |
| c     | 64        | 256   | 512             |
| d     | 192       | 768   | 768             |

**Total**: 256 + 256 + 256 + 768 = **1536 bytes** de dados.

**Padrões de acesso:**
- `a`, `b`, `c`: acessos sequenciais com stride de 4 bytes (1 int)
- `d`: acessos com stride de 12 bytes (3 ints) — pior localidade espacial

### 4.3 O ficheiro assembly

#### [workload.asm](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e3/workload.asm)

```
Linhas 1-3: Secção de dados
  .data / .align 4 / buffer: .zero 2048
  → Reserva 2048 bytes alinhados a 16 bytes. Os arrays estão dentro deste buffer.

Linhas 5-20: Setup de registos
  x12 → início do buffer (= endereço de a)
  x15 → buffer + 256  (= endereço de b)
  x6  → buffer + 512  (= endereço de c)
  x11 → buffer + 768  (= endereço de d)
  
  x14, x17, x10, x13 → ponteiros iteradores para a, b, c, d respetivamente
  x31=123, x30=234, x29=345, x28=456 → constantes a escrever

Linhas 22-31: Loop 1 (inicialização)
  sw x31, 0(x14) → a[i] = 123     (stride 4: addi x14, x14, 4)
  sw x30, 0(x17) → b[i] = 234     (stride 4: addi x17, x17, 4)
  sw x29, 0(x10) → c[i] = 345     (stride 4: addi x10, x10, 4)
  sw x28, 0(x13) → d[i*3] = 456   (stride 12: addi x13, x13, 12)
  bne x14, x15 → repete até a chegar ao endereço de b (64 iterações)

Linhas 33-44: Loop 2 (leitura + computação + escrita)
  lw x13, 0(x15) → lê b[i]
  lw x14, 0(x11) → lê d[i*3]
  addi x13, x13, 567 → b[i] + 567
  addi x14, x14, 678 → d[i*3] + 678
  sw x13, 0(x12) → a[i] = resultado
  sw x14, 0(x16) → c[i] = resultado
  Incrementos: x15+=4, x12+=4, x16+=4 (stride 4), x11+=12 (stride 12)

Linhas 46-49: Saída do programa (ecall com a7=10)
```

> [!IMPORTANT]
> **NÃO alteres o assembly!** Usar sempre o ficheiro fornecido. Mudar o código ou o layout de memória altera os resultados da cache.

### 4.4 As perguntas

#### a) Comparar presets do Ripes

Correr o workload com **3 presets** de cache que o Ripes oferece. Para cada um:
- Nome do preset, S (sets), A (ways), W (words/line), capacidade
- Write-hit policy, write-miss policy, replacement policy
- Hits, misses, writebacks, hit rate = hits/(hits+misses) × 100%

#### b) Selecionar configuração ótima (orçamento fixo)

**Restrição**: máximo **1024 bytes** (8192 bits) de dados na cache.

Fórmula: **C = S × A × W × 4 bytes ≤ 1024 bytes**

Ou em bits: **S × A × W × 32 ≤ 8192 bits**

Onde:
- S = número de **sets** (conjuntos)
- A = número de **ways** (vias por set = associatividade)
- W = número de **words** (palavras de 4 bytes) por cache line

Políticas fixas: **write-back**, **write-allocate**, **LRU**.

Requisitos:
- Testar **pelo menos 6** configurações diferentes
- Incluir **direct-mapped** (A=1) e **set-associative** (A>1)
- Incluir pelo menos **3 tamanhos diferentes de cache line** (W diferente)
- Usar o orçamento completo quando se compara associatividade e line size
- Apresentar tabela com S, A, W, capacidade, hits, misses, writebacks, hit rate
- **Selecionar** a configuração com menos misses

**Exemplos de configurações válidas (S×A×W×4 = 1024):**

| S | A | W | Line (bytes) | Capacidade |
|---|---|---|-------------|-----------|
| 256 | 1 | 1 | 4 | 1024 B |
| 128 | 1 | 2 | 8 | 1024 B |
| 64 | 1 | 4 | 16 | 1024 B |
| 32 | 1 | 8 | 32 | 1024 B |
| 16 | 1 | 16 | 64 | 1024 B |
| 32 | 2 | 4 | 16 | 1024 B |
| 16 | 2 | 8 | 32 | 1024 B |
| 8 | 2 | 16 | 64 | 1024 B |
| 16 | 4 | 4 | 16 | 1024 B |
| 8 | 4 | 8 | 32 | 1024 B |
| 4 | 4 | 16 | 64 | 1024 B |
| 8 | 8 | 4 | 16 | 1024 B |
| 4 | 8 | 8 | 32 | 1024 B |
| 2 | 8 | 16 | 64 | 1024 B |

> [!TIP]
> Para cada teste no Ripes: **reset** a simulação (cache vazia, estatísticas a zero), corre o programa **todo** (ambos os loops), e regista os resultados finais.

#### c) Justificação
- Explicar **porque** a configuração escolhida é melhor que pelo menos uma alternativa
- Referir o padrão de acessos (stride 4 em a/b/c, stride 12 em d)
- Discutir localidade espacial, conflitos, capacidade
- Responder: a mesma configuração seria a melhor para **qualquer** programa com o mesmo tamanho total de arrays? (Resposta esperada: **não** — depende do padrão de acessos)

---

## 5. O que entregar

### Documento de resposta (para todos os exercícios):
- Respostas às perguntas
- Tabelas preenchidas
- Gráficos incluídos (`cache_time.png`, `cache_misses.png`, screenshot do Ripes)

### Ficheiros ZIP:

**E1:**
```
L1/results.csv, L1/cache_table.md, L1/cache_time.png
L2/results.csv, L2/cache_table.md, L2/cache_time.png
```

**E2:**
```
L1/results.csv, L1/cache_table.md, L1/cache_misses.png, L1/event_details.txt
L2/results.csv, L2/cache_table.md, L2/cache_misses.png, L2/event_details.txt
```

**E3:** Nada extra — tudo no documento de resposta.

---

## 6. Resumo da estrutura do esqueleto

```
lab1_kit/
├── e1/                          ← Exercício 1 (timing)
│   ├── cache_profile.c          ← Benchmark: mede tempo por update
│   ├── Makefile                 ← Compila e corre
│   ├── run                      ← Script: compila + corre + gráfico
│   ├── plot_results.py          ← Gera tabela e gráfico
│   └── README.md                ← Instruções
├── e2/                          ← Exercício 2 (PAPI)
│   ├── papi-7.2.0/              ← Biblioteca PAPI (compilar primeiro!)
│   │   └── src/                 ← Configure + make aqui
│   └── programs/
│       └── cm1/
│           ├── cm1.c            ← Benchmark: conta cache misses via PAPI
│           ├── Makefile          ← Compila contra PAPI
│           ├── run              ← Script: compila + mede + gráfico
│           ├── plot_results.py  ← Gera tabela e gráfico
│           └── README.md        ← Instruções
└── e3/                          ← Exercício 3 (Ripes)
    └── workload.asm             ← Assembly RISC-V para carregar no Ripes
```

---

## 7. Passo a passo para resolver

### E1:
1. `cd e1 && make clean && bash run`
2. Abrir `cache_time.png` — identificar onde as curvas sobem → capacidade L1
3. Preencher tabela de offsets para 16 KiB
4. Alterar `WORKING_SET_MIN`/`MAX` em `cache_profile.c` para investigar L2
5. Guardar resultados L1, re-correr para L2
6. Analisar cache line size

### E2:
1. Compilar PAPI: `cd e2/papi-7.2.0/src && bash configure && make -j4`
2. Verificar eventos: `./utils/papi_avail -e PAPI_L1_DCM`
3. `cd ../../programs/cm1 && bash run L1 PAPI_L1_DCM`
4. Analisar `L1/cache_misses.png`
5. Alterar range em `cm1.c`, correr para L2: `bash run L2 PAPI_L2_DCM`
6. Comparar com E1

### E3:
1. Abrir Ripes, processador single-cycle 32-bit
2. Carregar `workload.asm`
3. Testar 3 presets + pelo menos 6 configurações personalizadas
4. Para cada: reset → run → anotar hits/misses/writebacks
5. Escolher a melhor (menos misses), justificar
