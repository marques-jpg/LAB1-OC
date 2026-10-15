# Guia Passo a Passo de Resolução: Lab 1 de OC (2026/2027)

> **Ambiente:** NixOS (x86_64) | **Processador Local:** AMD Ryzen 5 7640HS (Zen 4)  
> **Hierarquia Real da Máquina:**
> - **L1d:** 32 KiB por núcleo (8-way associative, 64 sets, linhas de 64 bytes)
> - **L2:** 1 MiB por núcleo (8-way associative, 2048 sets, linhas de 64 bytes)
> - **L3:** 16 MiB partilhada (16-way associative, linhas de 64 bytes)

---

## Índice
1. [Preparação do Ambiente no NixOS](#1-preparação-do-ambiente-no-nixos)
2. [Exercício 1 — Profiling de Cache via Tempo (e1)](#2-exercício-1--profiling-de-cache-via-tempo-e1)
   - [Pergunta a) Plataforma e Compilador](#pergunta-a-plataforma-e-compilador)
   - [Pergunta b) Tabela de Acessos para 16 KiB](#pergunta-b-tabela-de-acessos-para-16-kib)
   - [Pergunta c) Estimativa da L1 via Tempo](#pergunta-c-estimativa-da-l1-via-tempo)
   - [Pergunta d) Investigação da L2](#pergunta-d-investigação-da-l2)
   - [Pergunta e) Estimativa do Tamanho da Cache Line](#pergunta-e-estimativa-do-tamanho-da-cache-line)
3. [Exercício 2 — Profiling via Contadores PAPI (e2)](#3-exercício-2--profiling-via-contadores-papi-e2)
   - [Compilação prévia do PAPI](#compilação-prévia-do-papi)
   - [Pergunta a) Eventos e Hardware](#pergunta-a-eventos-e-hardware)
   - [Pergunta b) Experiência L1 com PAPI_L1_DCM](#pergunta-b-experiência-l1-com-papi_l1_dcm)
   - [Pergunta c) Experiência L2 com PAPI_L2_DCM](#pergunta-c-experiência-l2-com-papi_l2_dcm)
   - [Pergunta d) Estimativa da Cache Line com PAPI](#pergunta-d-estimativa-da-cache-line-com-papi)
   - [Pergunta e) Comparação e Justificação: Tempo vs Contadores](#pergunta-e-comparação-e-justificação-tempo-vs-contadores)
4. [Exercício 3 — Simulação Arquitetural no Ripes (e3)](#4-exercício-3--simulação-arquitetural-no-ripes-e3)
   - [Análise do workload e conflitos de memória](#análise-do-workload-e-conflitos-de-memória)
   - [Pergunta a) Comparação de Presets](#pergunta-a-comparação-de-presets)
   - [Pergunta b) Configuração Ótima (Orçamento de 1024 Bytes)](#pergunta-b-configuração-ótima-orçamento-de-1024-bytes)
   - [Pergunta c) Justificação Teórica](#pergunta-c-justificação-teórica)
5. [Checklist Final de Entrega](#5-checklist-final-de-entrega)

---

## 1. Preparação do Ambiente no NixOS

Graças ao `flake.nix` e ao `.envrc` criados no diretório raiz do projeto, todas as dependências estão configuradas.

### Como ativar o ambiente:
Sempre que entrares no terminal na pasta do projeto:
```bash
cd /home/marques/Documents/Guilherme/OC/LAB1
direnv allow   # (apenas necessário na primeira vez ou após alterar o flake)
```
Se não usares o `direnv` na tua shell atual, podes simplesmente entrar no ambiente com:
```bash
nix develop
```
Isto disponibiliza imediatamente: `gcc`, `make`, `python3` (com `matplotlib`), `lscpu` e o simulador `ripes`.

---

## 2. Exercício 1 — Profiling de Cache via Tempo (`e1`)

O objetivo de `e1` é observar o tempo médio por atualização de memória (`ns/update`) ao percorrer um array com diferentes tamanhos e strides, inferindo a capacidade da cache e o tamanho da cache line.

### Pergunta a) Plataforma e Compilador

**Comandos para obter as respostas exatas no teu terminal:**
```bash
# Modelo de processador e topologia
lscpu | grep -E "Model name|L1d|L2|L3"

# Sistema Operativo e Kernel
uname -srm

# Compilador e opções
gcc --version | head -n 1
```

**Valores para o relatório na tua máquina:**
- **Processador:** AMD Ryzen 5 7640HS w/ Radeon 760M Graphics (Zen 4, 6 núcleos / 12 threads)
- **Sistema Operativo:** Linux 6.18.20 (NixOS)
- **Compilador:** GCC 14 (ou versão reportada por `gcc --version`)
- **Opções de Compilação:** Extraídas de `e1/Makefile`: `-O2 -std=gnu11 -Wall -Wextra`
  - *O porquê destas opções:* O `-O2` permite otimizações gerais de registos e controlo de loops, mas sem desenrolamentos agressivos (`unroll-loops`) ou vetorizações excessivas que deturpassem a ordem de acessos escalares que queremos medir.

---

### Pergunta b) Tabela de Acessos para 16 KiB

Pede-se para completar a tabela para um array de $16\text{ KiB} = 16384\text{ bytes}$.

#### Dedução matemática:
- **Tamanho $N$:** $16384$ bytes.
- **Offsets acedidos:** O loop percorre `index = 0; index < limit; index += stride`. Os quatro primeiros acessos ocorrem em `0, stride, 2*stride, 3*stride`.
- **Número de elementos atualizados por passagem:**  
  Como cada passo avança de `stride` em `stride` até cobrir todo o tamanho $N$, o número de elementos visitados por passagem é:
  $$\text{updates por passagem} = \frac{N}{\text{stride}} = \frac{16384}{\text{stride}}$$

#### Tabela preenchida:
| Stride (bytes) | Primeiros 4 byte offsets acedidos | Número de elementos atualizados por passagem |
| :---: | :---: | :---: |
| **1** | `0, 1, 2, 3` | $16384 / 1 = \mathbf{16384}$ |
| **32** | `0, 32, 64, 96` | $16384 / 32 = \mathbf{512}$ |
| **64** | `0, 64, 128, 192` | $16384 / 64 = \mathbf{256}$ |

---

### Pergunta c) Estimativa da L1 via Tempo

#### Passo a passo de execução:
```bash
cd lab1_kit_v1.1/lab1_kit/e1
make clean
bash run
```
Isto executa o benchmark e gera três ficheiros em `e1/`:
- `results.csv`: tempos brutos de todas as 10 amostras
- `cache_table.md`: resumo com medianas, mínimos e máximos
- `cache_time.png`: gráfico de linhas (Stride vs Tempo por update)

#### Como interpretar o gráfico `cache_time.png`:
1. **Curvas baixas e sobrepostas:** Para tamanhos de array de $4\text{ KiB}$, $8\text{ KiB}$, $16\text{ KiB}$ e $32\text{ KiB}$, o tempo por update permanece muito baixo (geralmente abaixo de 1–2 ns).  
   *O porquê:* O array cabe integralmente na cache de dados L1 ($32\text{ KiB}$ por núcleo no Ryzen 7640HS). Todos os acessos subsequentes ao warm-up encontram o bloco em L1 (L1 Hits).
2. **O salto abrupto (Transição de Capacidade):** Quando o array atinge $64\text{ KiB}$ ou mais, a curva sobe consideravelmente a partir de strides médios/altos (passando para 3–6+ ns).  
   *O porquê:* Um array de $64\text{ KiB}$ excede a capacidade de $32\text{ KiB}$ da L1d. Cada passagem expulsa blocos da passagem anterior, forçando a CPU a ir buscar linhas à cache L2 (L1 Miss, L2 Hit), aumentando a latência.
3. **Estimativa a reportar:**  
   **Capacidade da L1d:** **32 KiB** (ou o intervalo $[32\text{ KiB}, 64\text{ KiB}]$).
4. **Justificação no relatório:** Citar os valores exatos de `cache_table.md`.  
   *Exemplo:* "Para um stride de 64 B, a mediana do tempo por update é de ~X.XX ns para o array de 32 KiB, mas salta para ~Y.YY ns para o array de 64 KiB. Como a partir de 64 KiB há um aumento sustentado do tempo por acesso devido à expulsão de linhas entre passagens consecutivas, a capacidade da L1 situa-se em 32 KiB."

---

### Pergunta d) Investigação da L2

A cache L2 é maior (no teu Ryzen 5 7640HS, tem $1\text{ MiB}$ por núcleo). O range default (4 KiB a 1 MiB) não mostra claramente a transição da L2 para a L3.

#### Passo 1: Guardar os resultados de L1
Antes de alterar código, cria a pasta de entrega para L1:
```bash
cd /home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e1
mkdir -p L1
cp results.csv cache_table.md cache_time.png L1/
```

#### Passo 2: Alterar `cache_profile.c` para L2
Edita as linhas 6 e 7 de `cache_profile.c`:
- `WORKING_SET_MIN`: O dobro da estimativa da L1 arredondada a potência de 2 $\rightarrow$ `(64 * 1024)` (64 KiB).
- `WORKING_SET_MAX`: Sugerido pelo enunciado $\rightarrow$ `(64 * 1024 * 1024)` (64 MiB).

```c
#define WORKING_SET_MIN (64 * 1024)        // 64 KiB
#define WORKING_SET_MAX (64 * 1024 * 1024) // 64 MiB
```

#### Passo 3: Executar a experiência L2
```bash
make clean
bash run
```
*Atenção:* O teste com arrays até 64 MiB pode demorar 1 a 2 minutos porque arrays grandes requerem múltiplos acessos à RAM/L3.

#### Passo 4: Guardar os resultados de L2
```bash
mkdir -p L2
cp results.csv cache_table.md cache_time.png L2/
```

#### Como interpretar o gráfico de L2:
- Entre $64\text{ KiB}$ e $1\text{ MiB}$, as curvas mantêm-se no patamar de latência de L2.
- A partir de **$2\text{ MiB}$**, observa-se novo salto nos tempos médios por update (transição para L3 e memória principal).
- **Estimativa a reportar:** **1 MiB** (ou intervalo $[1\text{ MiB}, 2\text{ MiB}]$).
- **Justificação:** Mostrar os tempos de `cache_table.md` comparando $1\text{ MiB}$ e $2\text{ MiB}$ para strides iguais (por exemplo, stride de 64 ou 128 bytes).

---

### Pergunta e) Estimativa do Tamanho da Cache Line

O enunciado pede para escolher um tamanho de array que seja **maior que L1 mas menor que L2** (exemplo: **$128\text{ KiB}$** ou **$256\text{ KiB}$**).

#### O porquê do comportamento teórico da curva Tempo vs. Stride:
1. **Para Stride = 1 byte:**  
   Cada linha de cache de $64\text{ bytes}$ é trazida uma vez e reaproveitada durante as próximas 63 iterações consecutivas. A latência da falha de L1 é amortizada por 64 updates.
2. **À medida que o Stride aumenta (2, 4, 8, 16, 32 bytes):**  
   O número de reutilizações por linha diminui ($64/\text{stride}$). Logo, o tempo médio por update **aumenta**.
3. **Quando o Stride atinge o tamanho da Cache Line ($64\text{ bytes}$):**  
   Cada acesso passa a cair numa nova linha de cache. Acaba todo o reaproveitamento espacial!
4. **Para Stride $\ge 64\text{ bytes}$:**  
   Não há mais degradação por perda de localidade espacial (cada update já sofria 1 miss por acesso). A curva atinge um **plateau** (estabiliza).  
   *(Nota: para strides gigantescos próximos de metade do array, o número total de linhas tocadas é tão reduzido que pode haver reuso temporal espúrio e quedas).*

#### Conclusão para o relatório:
- **Tamanho estimado da linha de cache:** **64 bytes** (ou intervalo $[32\text{ B}, 64\text{ B}]$ se a transição for suave).
- **Justificação:** A curva do array de $128\text{ KiB}$ cresce monotonicamente entre strides de 1 B e 32 B, estabilizando num patamar a partir de **stride = 64 B**, o que evidencia que a partir deste ponto cada acesso necessita de transferir uma nova linha de cache.

---

## 3. Exercício 2 — Profiling via Contadores PAPI (`e2`)

No Exercício 1, medimos tempo. Contudo, os processadores modernos possuem execução fora de ordem (*out-of-order execution*), *hardware prefetchers* agressivos e *store buffers*, que podem esconder ou mascarar latências de acesso à memória.  
No Exercício 2, usamos o **PAPI** para consultar os registos de desempenho internos do processador (PMU - Performance Monitoring Unit), medindo **exatamente quantas faltas de cache (misses)** aconteceram.

---

### Compilação prévia do PAPI

Se ainda não compilaste o PAPI:
```bash
cd /home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/papi-7.2.0/src
bash configure
make -j4
```
Podes verificar os eventos com:
```bash
./utils/papi_avail -e PAPI_L1_DCM
./utils/papi_avail -e PAPI_L2_DCM
```
*(Já validámos que no teu AMD Ryzen 5 7640HS ambos os eventos estão 100% disponíveis).*

---

### Pergunta a) Eventos e Hardware

- **Processador:** AMD Ryzen 5 7640HS (Zen 4)
- **SO:** Linux 6.18.20 (NixOS)
- **Compilador:** GCC com flags do Makefile (`-O2 -std=c11 -Wall -Wextra`)
- **Eventos utilizados:**
  - **L1:** `PAPI_L1_DCM` — *Level 1 data cache misses*.
    - Descrição nativa no teu processador: `REQUESTS_TO_L2_GROUP1` (contabiliza pedidos que falham em L1 e têm de requisitar linha à L2).
  - **L2:** `PAPI_L2_DCM` — *Level 2 data cache misses*.
    - Descrição nativa: `CORE_TO_L2_CACHEABLE_REQUEST_ACCESS_STATUS:LS_RD_BLK_C` (contabiliza pedidos de cache de dados que falham em L2).
  *(Ambos os detalhes exatos são gravados automaticamente no ficheiro `event_details.txt` pelo script `run`).*

---

### Pergunta b) Experiência L1 com PAPI_L1_DCM

#### Execução:
```bash
cd /home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e2/programs/cm1
bash run L1 PAPI_L1_DCM
```
O script compila `cm1`, executa os testes para arrays de 4 KiB a 1 MiB e guarda tudo na pasta `L1/`:
- `L1/results.csv`
- `L1/cache_table.md`
- `L1/cache_misses.png`
- `L1/event_details.txt`

#### Como interpretar o gráfico `L1/cache_misses.png`:
- Para arrays $\le 32\text{ KiB}$: o valor de `events_per_update` é praticamente **0** em todos os strides!
- Para arrays $\ge 64\text{ KiB}$: os misses por update sobem abruptamente com o stride.
- **Estimativa:** **32 KiB**.
- **O porquê:** Enquanto o array cabe em L1 ($32\text{ KiB}$), as passagens subsequentes ao warm-up não geram nenhum miss. Quando o array passa para $64\text{ KiB}$, a capacidade é esgotada e ocorrem misses em todas as passagens de medição.

---

### Pergunta c) Experiência L2 com PAPI_L2_DCM

Para medir a L2, precisamos de testar arrays que excedam o tamanho da L2 ($1\text{ MiB}$).

#### Passo 1: Ajustar o código `cm1.c`
Abre `cm1.c` e altera o intervalo de pesquisa nas linhas 17 e 20:
```c
#ifndef WORKING_SET_MIN
#define WORKING_SET_MIN (64ULL * 1024)         // 64 KiB
#endif
#ifndef WORKING_SET_MAX
#define WORKING_SET_MAX (64ULL * 1024 * 1024)  // 64 MiB
#endif
```

#### Passo 2: Executar o teste de L2
```bash
bash run L2 PAPI_L2_DCM
```
*(Os ficheiros serão automaticamente gravados na pasta `L2/`).*

#### Como interpretar `L2/cache_misses.png`:
- Para arrays até $1\text{ MiB}$, o valor de misses L2 por update é quase nulo (os dados cabem na L2 após falharem em L1).
- A partir de **$2\text{ MiB}$**, os misses em L2 disparam substancialmente.
- **Estimativa:** **1 MiB** (ou intervalo $[1\text{ MiB}, 2\text{ MiB}]$).

---

### Pergunta d) Estimativa da Cache Line com PAPI

No gráfico de L1 (`L1/cache_misses.png`), seleciona um array entre L1 e L2 (ex: **$128\text{ KiB}$** ou **$256\text{ KiB}$**).
- Para **stride = 1**: os misses por update são aproximadamente $\frac{1}{64} \approx 0.015$ misses/update (1 miss a cada 64 acessos de 1 byte).
- Para **stride = 2**: cerca de $\frac{1}{32} \approx 0.031$ misses/update.
- Para **stride = 16**: $\frac{1}{4} = 0.25$ misses/update.
- Para **stride = 32**: $\frac{1}{2} = 0.50$ misses/update.
- Para **stride = 64**: atinge **$\approx 1.0$ miss por update**!
- Para **stride > 64**: estabiliza em $\approx 1.0$ (plateau), porque cada acesso toca uma linha de cache diferente.
- **Conclusão:** O patamar é atingido exatamente em **64 bytes**, confirmando que a linha de cache L1d é de **64 bytes**.

---

### Pergunta e) Comparação e Justificação: Tempo vs Contadores

No relatório, responde destacando:
1. **Claridade das Transições:**
   - No teste de tempo (E1), a transição tem "ruído" porque a latência é amortizada pelo escalonador da CPU, pipelines superscalares e pelo prefetcher automático de hardware (que tenta adivinhar o stride e trazer linhas antecipadamente).
   - Nos contadores PAPI (E2), a transição é **muito mais nítida e determinística**: a taxa de misses salta quase verticalmente de 0 para valores proporcionais a $1/\text{stride}$, sem qualquer interferência de tempos de execução.
2. **Concordância dos Parâmetros:**
   - Ambos os métodos devem apontar para a mesma arquitetura:
     - **L1d:** 32 KiB
     - **L2:** 1 MiB
     - **Cache Line:** 64 bytes

---

## 4. Exercício 3 — Simulação Arquitetural no Ripes (`e3`)

No exercício 3, saímos do hardware real e entramos no simulador **Ripes** para explorar o compromisso entre **capacidade**, **tamanho de linha** e **associatividade** num ambiente RISC-V de ciclo único de 32 bits (*32-bit single-cycle processor*).

### Análise do workload e conflitos de memória

O ficheiro assembly é [workload.asm](file:///home/marques/Documents/Guilherme/OC/LAB1/lab1_kit_v1.1/lab1_kit/e3/workload.asm).  
O código manipula quatro arrays no mesmo `buffer` de 2048 bytes:
- Array `a`: offset `0` (64 inteiros = 256 bytes) $\rightarrow$ endereços `[0 .. 255]`
- Array `b`: offset `256` (64 inteiros = 256 bytes) $\rightarrow$ endereços `[256 .. 511]`
- Array `c`: offset `512` (64 inteiros = 256 bytes) $\rightarrow$ endereços `[512 .. 767]`
- Array `d`: offset `768` (192 inteiros = 768 bytes) $\rightarrow$ endereços `[768 .. 1535]`

Total de dados tocados: $256 + 256 + 256 + 768 = \mathbf{1536\text{ bytes}}$.

#### Pontos críticos de concorrência:
- No **Loop 1**, a cada iteração $i$, escreve-se em `a[i]`, `b[i]`, `c[i]` e `d[3*i]`.
- No **Loop 2**, a cada iteração $i$, lê-se `b[i]` e `d[3*i]` e escreve-se em `a[i]` e `c[i]`.
- **Atenção aos offsets:** Nota que $0, 256, 512, 768$ são todos múltiplos de 256! Numa cache direct-mapped com poucos sets, posições com o mesmo índice mapeiam para **o mesmo set da cache**, gerando **conflitos destrutivos** (*conflict misses*).

---

### Pergunta a) Comparação de Presets

#### Como fazer no Ripes:
1. Abre o Ripes (podes executar `ripes` no terminal).
2. Seleciona o processador: **Single-cycle 32-bit**.
3. No separador de código, carrega `e3/workload.asm`.
4. Abre o separador **Memory / Cache** e foca-te na **Data Cache (D-Cache)**.
5. Seleciona sucessivamente 3 presets existentes no menu dropdown da D-Cache.
6. Para cada preset:
   - Clica no botão **Reset** (para limpar a simulação e cache).
   - Clica em **Run** (executar até ao final, sem paragens).
   - Anota os dados na tabela do teu relatório.

#### Fórmula da taxa de acerto:
$$\text{Hit Rate} = \frac{\text{Hits}}{\text{Hits} + \text{Misses}} \times 100\%$$

Regista na tabela:
- Nome do preset
- $S$ (número de sets), $A$ (ways / associatividade), $W$ (palavras de 4B por linha)
- Capacidade de dados em bytes ($C = S \times A \times W \times 4$)
- Políticas: Write-hit (Write-back ou Write-through), Write-miss (Write-allocate ou No-allocate), Replacement (LRU, Random, FIFO)
- Estatísticas finais: Hits, Misses, Writebacks, Hit Rate (%)

---

### Pergunta b) Configuração Ótima (Orçamento de 1024 Bytes)

#### A restrição de orçamento:
A cache de dados pode armazenar no máximo **8192 bits = 1024 bytes** de dados.
$$S \times A \times W \times 4 \le 1024\text{ bytes} \iff S \times A \times W \le 256$$

Políticas obrigatórias fixadas pelo enunciado:
- **Write-hit:** Write-back
- **Write-miss:** Write-allocate
- **Replacement:** LRU

#### Requisitos do teste:
- Testar **pelo menos 6 configurações distintas**.
- Incluir configurações **direct-mapped** ($A = 1$) e **set-associative** ($A > 1$).
- Incluir pelo menos **3 tamanhos de linha diferentes** (ex: $W = 2$ [8B], $W = 4$ [16B], $W = 8$ [32B], $W = 16$ [64B]).
- Usar o orçamento total ($S \times A \times W \times 4 = 1024$).

#### Tabela de 7 configurações recomendadas para testares:

| Config | Sets ($S$) | Ways ($A$) | Words/line ($W$) | Line Size (B) | Capacidade | Tipo |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **C1** | 64 | 1 | 4 | 16 B | 1024 B | Direct-Mapped |
| **C2** | 32 | 1 | 8 | 32 B | 1024 B | Direct-Mapped |
| **C3** | 16 | 1 | 16 | 64 B | 1024 B | Direct-Mapped |
| **C4** | 16 | 2 | 8 | 32 B | 1024 B | 2-Way Associative |
| **C5** | 8 | 4 | 8 | 32 B | 1024 B | 4-Way Associative |
| **C6** | 4 | 4 | 16 | 64 B | 1024 B | 4-Way Associative |
| **C7** | 4 | 8 | 8 | 32 B | 1024 B | 8-Way Associative |

#### Procedimento no Ripes para cada configuração:
1. No painel de configuração da D-Cache:
   - Define **Lines (Sets)**: $S$
   - Define **Ways**: $A$
   - Define **Words per Line**: $W$
   - Define Write policy: **Write-back**, Write-miss: **Write-allocate**, Replacement: **LRU**
2. Clica no botão **Reset** (muito importante para zerar os contadores).
3. Clica em **Run** até o programa terminar (`ecall` de exit).
4. Anota: Hits, Misses, Writebacks, Hit Rate.
5. Identifica qual das configurações obteve o **menor número de misses**.
6. Tira um **screenshot** do Ripes com a configuração vencedora e respetivas estatísticas para incluir no relatório!

---

### Pergunta c) Justificação Teórica

Na resposta a esta pergunta, deves demonstrar compreensão sólida dos 3 tipos de misses:

1. **Por que é que Direct-Mapped ($A=1$) tem fraco desempenho neste workload?**
   - Os arrays `a`, `b`, `c`, `d` começam nos offsets $0, 256, 512, 768$.
   - Como os loops acedem aos quatro arrays na mesma iteração ($a[i], b[i], c[i], d[3*i]$), se a cache for direct-mapped, as quatro posições mapeiam para sets que competem entre si, causando expulsões mútuas constantes (**conflict misses** repetidos em todas as iterações).
2. **Por que é que Associatividade de 4 vias ($A=4$) melhora dramaticamente?**
   - Como cada iteração toca em 4 fluxos de dados distintos simultaneamente (`a`, `b`, `c`, `d`), uma associatividade de 4 vias ($A \ge 4$) permite que os 4 blocos coexistam no mesmo set sem se expulsarem mutuamente.
3. **Qual o impacto do tamanho da Cache Line ($W$)?**
   - Os arrays `a`, `b` e `c` são acedidos com stride de 4 bytes (sequencial). Linhas maiores ($W=8$ [32B] ou $W=16$ [64B]) trazem múltiplos elementos adjacentes de uma só vez, maximizando a **localidade espacial** e reduzindo os compulsory misses.
   - Contudo, para o array `d`, o acesso é com stride de 12 bytes ($3 \times 4\text{ B}$). Linhas excessivamente grandes trazem dados de `d` que nunca serão usados, ocupando capacidade preciosa da cache. Portanto, linhas moderadas/grandes (32 B ou 64 B) com $A=4$ ou $A=8$ costumam atingir o ponto ótimo.
4. **Essa configuração seria ótima para qualquer programa com o mesmo volume de dados?**
   - **Não!** A eficácia da cache depende estritamente do **padrão de acesso à memória** (stride, ordem temporal, número de fluxos concorrentes). Se outro programa acedesse a um único array de forma puramente sequencial, uma cache direct-mapped com linhas grandes seria ideal; se acedesse aleatoriamente, linhas grandes causariam poluição de cache sem qualquer benefício espacial.

---

## 5. Checklist Final de Entrega

O relatório e os ficheiros devem ser submetidos de acordo com as regras do enunciado:

### Documento de Resposta (PDF):
- [ ] Todas as perguntas de E1, E2 e E3 respondidas
- [ ] Gráfico `cache_time.png` de E1 para L1 incorporado
- [ ] Gráfico `cache_time.png` de E1 para L2 incorporado
- [ ] Tabela preenchida de E1 pergunta b)
- [ ] Gráfico `cache_misses.png` de E2 para L1 incorporado
- [ ] Gráfico `cache_misses.png` de E2 para L2 incorporado
- [ ] Tabelas de presets e configurações de E3 incorporadas
- [ ] Screenshot do Ripes da configuração vencedora em E3 incluído

### Arquivo ZIP de E1:
Uma pasta `L1/` e uma pasta `L2/` contendo:
- `L1/results.csv`, `L1/cache_table.md`, `L1/cache_time.png`
- `L2/results.csv`, `L2/cache_table.md`, `L2/cache_time.png`

### Arquivo ZIP de E2:
Uma pasta `L1/` e uma pasta `L2/` contendo:
- `L1/results.csv`, `L1/cache_table.md`, `L1/cache_misses.png`, `L1/event_details.txt`
- `L2/results.csv`, `L2/cache_table.md`, `L2/cache_misses.png`, `L2/event_details.txt`

*(Para o E3 não é necessário ZIP, apenas as respostas e screenshot no documento PDF).*
