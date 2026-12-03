# -*- coding: utf-8 -*-
"""
SIGIC - Sistema Inteligente de Gerenciamento da Infraestrutura da Colônia
Projeto: Aurora Siger (Marte)

Arquivo principal de execução:  python codigo_fonte.py

Conteúdos utilizados (somente o que foi estudado na fase):
  - Grafos (lista e matriz de adjacência)
  - BFS, DFS e Dijkstra
  - Listas, tuplas, dicionários e matrizes em Python
  - Modelagem matemática e otimização (cálculo diferencial aplicado)
  - Sustentabilidade e governança (ESG)

Nenhuma biblioteca externa é necessária.
"""

import math

# =====================================================================
# 1. DADOS DA INFRAESTRUTURA
# =====================================================================

# TUPLAS: informações FIXAS de cada módulo (id, nome, função).
# Usamos tupla porque esses dados não mudam durante a execução.
MODULOS_FIXOS = [
    ("GER", "Geração Solar",           "Gera energia para toda a base"),
    ("ARM", "Armazenamento de Energia", "Armazena a energia produzida"),
    ("CC",  "Centro de Controle",      "Monitora e gerencia a colônia"),
    ("HAB", "Habitação",               "Acomoda a tripulação"),
    ("OXI", "Produção de Oxigênio",    "Gera e distribui oxigênio"),
    ("AGR", "Agricultura",             "Produz alimentos"),
    ("LAB", "Laboratório Científico",  "Pesquisa e análise de materiais"),
    ("COM", "Comunicação",             "Dados internos e contato com a Terra"),
    ("MED", "Suporte Médico",          "Atendimento e saúde da tripulação"),
]

# DICIONÁRIO: informações VARIÁVEIS de cada módulo (chave = id do módulo).
#   consumo    : kW consumidos (valor negativo = módulo que GERA energia)
#   prioridade : 1 (baixa) a 5 (vital para a sobrevivência)
#   capacidade : kWh que o módulo consegue armazenar
#   comunicacao: trocas de informação por hora
#   status     : "ativo", "manutencao" ou "alerta"
DADOS = {
    "GER": {"consumo": -260, "prioridade": 5, "capacidade": 0,   "comunicacao": 20, "status": "ativo"},
    "ARM": {"consumo": 5,    "prioridade": 4, "capacidade": 800, "comunicacao": 30, "status": "ativo"},
    "CC":  {"consumo": 25,   "prioridade": 4, "capacidade": 20,  "comunicacao": 90, "status": "ativo"},
    "HAB": {"consumo": 40,   "prioridade": 5, "capacidade": 60,  "comunicacao": 40, "status": "ativo"},
    "OXI": {"consumo": 45,   "prioridade": 5, "capacidade": 50,  "comunicacao": 35, "status": "ativo"},
    "AGR": {"consumo": 35,   "prioridade": 3, "capacidade": 30,  "comunicacao": 15, "status": "ativo"},
    "LAB": {"consumo": 30,   "prioridade": 2, "capacidade": 25,  "comunicacao": 25, "status": "ativo"},
    "COM": {"consumo": 15,   "prioridade": 4, "capacidade": 10,  "comunicacao": 80, "status": "ativo"},
    "MED": {"consumo": 20,   "prioridade": 5, "capacidade": 40,  "comunicacao": 30, "status": "ativo"},
}

# LISTA DE TUPLAS: conexões (origem, destino, distância em metros).
# O peso de cada aresta é a distância: quanto maior, maior a perda de energia
# e o tempo de transmissão. A rede é NÃO DIRECIONADA (vale nos dois sentidos).
CONEXOES = [
    ("GER", "ARM", 150),
    ("GER", "OXI", 300),
    ("ARM", "CC", 200),
    ("ARM", "HAB", 300),
    ("ARM", "OXI", 250),
    ("ARM", "MED", 400),
    ("CC", "HAB", 120),
    ("CC", "COM", 100),     # Comunicação só se liga ao Centro de Controle
    ("CC", "LAB", 220),
    ("CC", "MED", 180),
    ("HAB", "MED", 150),
    ("HAB", "AGR", 280),
    ("HAB", "OXI", 220),
    ("OXI", "AGR", 200),
    ("LAB", "AGR", 350),
]

# Constantes dos modelos matemáticos
K_PERDA = 5e-6         # coeficiente de perda: perda(kW) = K * distancia * P^2
TAXA_CRESCIMENTO = 0.03  # crescimento mensal do consumo (3% ao mês)


# =====================================================================
# 2. REPRESENTAÇÃO DO GRAFO
# =====================================================================

def nome(id_modulo):
    """Devolve o nome completo de um módulo a partir do id."""
    for (i, n, _) in MODULOS_FIXOS:
        if i == id_modulo:
            return n
    return id_modulo


def lista_ids():
    """LISTA com os ids dos módulos, na ordem de MODULOS_FIXOS."""
    return [m[0] for m in MODULOS_FIXOS]


def construir_lista_adjacencia(conexoes):
    """
    Monta a LISTA DE ADJACÊNCIA: dicionário {modulo: [(vizinho, peso), ...]}.
    Vantagem: usa pouca memória em redes esparsas (poucas conexões).
    """
    grafo = {i: [] for i in lista_ids()}
    for (a, b, peso) in conexoes:
        grafo[a].append((b, peso))
        grafo[b].append((a, peso))   # não direcionado
    return grafo


def construir_matriz_adjacencia(conexoes):
    """
    Monta a MATRIZ DE ADJACÊNCIA (lista de listas). Posição [i][j] guarda
    o peso da conexão entre i e j (0 = sem conexão).
    Vantagem: consulta imediata se existe conexão entre dois módulos.
    """
    ids = lista_ids()
    n = len(ids)
    matriz = [[0] * n for _ in range(n)]
    for (a, b, peso) in conexoes:
        i, j = ids.index(a), ids.index(b)
        matriz[i][j] = peso
        matriz[j][i] = peso
    return matriz


# =====================================================================
# 3. ALGORITMOS DE REDES
# =====================================================================

def bfs(grafo, inicio, ignorar=None):
    """
    BUSCA EM LARGURA (BFS): visita primeiro os vizinhos mais próximos.
    Retorna a lista de módulos na ordem visitada (com o nº de saltos).
    'ignorar' é um conjunto de módulos considerados fora de operação.
    """
    ignorar = ignorar or set()
    visitados = [inicio]
    saltos = {inicio: 0}
    fila = [inicio]
    while fila:
        atual = fila.pop(0)
        for (viz, _) in grafo[atual]:
            if viz not in visitados and viz not in ignorar:
                visitados.append(viz)
                saltos[viz] = saltos[atual] + 1
                fila.append(viz)
    return [(v, saltos[v]) for v in visitados]


def dfs(grafo, inicio, visitados=None):
    """
    BUSCA EM PROFUNDIDADE (DFS): segue um caminho até o fim antes de voltar.
    Implementação recursiva. Retorna a lista de módulos na ordem visitada.
    """
    if visitados is None:
        visitados = []
    visitados.append(inicio)
    for (viz, _) in grafo[inicio]:
        if viz not in visitados:
            dfs(grafo, viz, visitados)
    return visitados


def dijkstra(grafo, origem, ignorar=None, arestas_removidas=None):
    """
    ALGORITMO DE DIJKSTRA: menor distância da origem até todos os módulos.
    Retorna (distancias, anteriores). 'anteriores' permite reconstruir a rota.
    Parâmetros opcionais permitem simular falhas (módulos ou conexões fora).
    """
    ignorar = ignorar or set()
    arestas_removidas = arestas_removidas or set()
    INF = float("inf")
    dist = {v: INF for v in grafo}
    anterior = {v: None for v in grafo}
    dist[origem] = 0
    pendentes = [v for v in grafo if v not in ignorar]

    while pendentes:
        # escolhe o pendente com menor distância conhecida
        atual = min(pendentes, key=lambda v: dist[v])
        if dist[atual] == INF:
            break                      # o que sobrou é inalcançável
        pendentes.remove(atual)
        for (viz, peso) in grafo[atual]:
            if viz in ignorar:
                continue
            if frozenset((atual, viz)) in arestas_removidas:
                continue
            nova = dist[atual] + peso
            if nova < dist[viz]:       # relaxamento da aresta
                dist[viz] = nova
                anterior[viz] = atual
    return dist, anterior


def reconstruir_rota(anterior, origem, destino):
    """Reconstrói a rota (lista de módulos) usando o dicionário 'anterior'."""
    rota = []
    v = destino
    while v is not None:
        rota.append(v)
        v = anterior[v]
    rota.reverse()
    return rota if rota and rota[0] == origem else []


def eficiencia_rota(rota, potencia):
    """
    Eficiência de transmissão de uma rota (0 a 1) ao enviar 'potencia' kW.
    Usa o mesmo Modelo 1 de perdas (ver seção 4):
        perda = K * D * P^2   ->   eficiência = 1 - perda/P = 1 - K * D * P
    onde D é a distância total da rota em metros.
    """
    pesos = {frozenset((a, b)): p for (a, b, p) in CONEXOES}
    D = sum(pesos[frozenset((rota[i], rota[i + 1]))] for i in range(len(rota) - 1))
    return max(0.0, 1 - K_PERDA * D * potencia)


def conectado(grafo, ignorar=None, arestas_removidas=None):
    """Usa BFS para verificar se todos os módulos restantes se alcançam."""
    ignorar = ignorar or set()
    arestas_removidas = arestas_removidas or set()
    restantes = [v for v in grafo if v not in ignorar]
    if not restantes:
        return True
    # BFS manual respeitando falhas
    visitados = [restantes[0]]
    fila = [restantes[0]]
    while fila:
        atual = fila.pop(0)
        for (viz, _) in grafo[atual]:
            if (viz in ignorar or viz in visitados or
                    frozenset((atual, viz)) in arestas_removidas):
                continue
            visitados.append(viz)
            fila.append(viz)
    return len(visitados) == len(restantes)


def pontos_criticos(grafo, conexoes):
    """
    Detecta módulos e conexões CRÍTICOS: se forem removidos, a rede se divide.
    Método: remove um elemento por vez e testa a conectividade com BFS.
    """
    modulos_criticos = [v for v in grafo if not conectado(grafo, ignorar={v})]
    conexoes_criticas = [(a, b) for (a, b, _) in conexoes
                         if not conectado(grafo, arestas_removidas={frozenset((a, b))})]
    return modulos_criticos, conexoes_criticas


# =====================================================================
# 4. MODELAGEM MATEMÁTICA E OTIMIZAÇÃO
# =====================================================================
#
# Modelo 1 - Perda energética em uma conexão:
#       P_perda(P) = k * d * P^2
#   k = coeficiente (resistência por metro), d = distância (m),
#   P = potência transmitida (kW).
#   Derivada: dP_perda/dP = 2*k*d*P  (perda marginal: cresce com P).
#
# Modelo 2 - Otimização da divisão de potência entre duas rotas paralelas:
#   R1 = k*D1 e R2 = k*D2 (D = distância total da rota).
#   Perda total: L(P1) = R1*P1^2 + R2*(P - P1)^2
#   L'(P1) = 2*R1*P1 - 2*R2*(P - P1) = 0   ->   P1* = P*R2/(R1+R2)
#   L''(P1) = 2*(R1+R2) > 0  -> é um MÍNIMO.
#
# Modelo 3 - Crescimento do consumo:
#       C(t) = C0 * e^(r*t)        C'(t) = r * C(t)
#   Tempo até o consumo atingir a geração G:  t = ln(G/C0) / r
# =====================================================================

def perda_conexao(potencia, distancia):
    """Modelo 1: perda (kW) ao transmitir 'potencia' kW por 'distancia' m."""
    return K_PERDA * distancia * potencia ** 2


def perda_marginal(potencia, distancia):
    """Derivada do Modelo 1: variação da perda por kW adicional."""
    return 2 * K_PERDA * distancia * potencia


def distancia_total(grafo, rota):
    """Soma das distâncias dos trechos de uma rota."""
    pesos = {frozenset((a, b)): p for (a, b, p) in CONEXOES}
    return sum(pesos[frozenset((rota[i], rota[i + 1]))] for i in range(len(rota) - 1))


def duas_rotas(grafo, origem, destino):
    """
    Encontra a melhor rota e uma rota alternativa (sem usar as conexões
    da primeira) para aplicar a otimização do Modelo 2.
    """
    dist, ant = dijkstra(grafo, origem)
    r1 = reconstruir_rota(ant, origem, destino)
    if not r1:
        return None, None
    removidas = {frozenset((r1[i], r1[i + 1])) for i in range(len(r1) - 1)}
    dist2, ant2 = dijkstra(grafo, origem, arestas_removidas=removidas)
    r2 = reconstruir_rota(ant2, origem, destino)
    return r1, (r2 if r2 else None)


def consumo_total():
    """Soma o consumo de todos os módulos consumidores (kW)."""
    return sum(d["consumo"] for d in DADOS.values() if d["consumo"] > 0)


def geracao_total():
    """Soma a geração (kW) dos módulos geradores."""
    return -sum(d["consumo"] for d in DADOS.values() if d["consumo"] < 0)


# =====================================================================
# 5. FUNÇÕES DE INTERFACE (MENU NO TERMINAL)
# =====================================================================

def linha(titulo=""):
    print("\n" + "=" * 64)
    if titulo:
        print(titulo)
        print("=" * 64)


def escolher_modulo(mensagem):
    """Mostra a lista numerada de módulos e devolve o id escolhido."""
    print(mensagem)
    for k, (i, n, _) in enumerate(MODULOS_FIXOS, start=1):
        print(f"  {k}. {n} ({i})")
    while True:
        entrada = input("Digite o número do módulo: ").strip()
        if entrada.isdigit() and 1 <= int(entrada) <= len(MODULOS_FIXOS):
            return MODULOS_FIXOS[int(entrada) - 1][0]
        print("Opção inválida. Tente novamente.")


def ler_numero(mensagem, padrao):
    """Lê um número do usuário; se vazio ou inválido, usa o padrão."""
    entrada = input(f"{mensagem} [padrão {padrao}]: ").strip().replace(",", ".")
    try:
        return float(entrada)
    except ValueError:
        return padrao


def mostrar_rota(rota, dist_total, potencia=None):
    texto = " -> ".join(nome(v) for v in rota)
    print(f"  Rota: {texto}")
    print(f"  Distância total: {dist_total} m | Saltos: {len(rota) - 1}")
    if potencia:
        print(f"  Eficiência ao enviar {potencia:.0f} kW: "
              f"{eficiencia_rota(rota, potencia) * 100:.1f}%")


# ---------- Opção 1: visualizar a rede ----------
def opcao_visualizar(grafo, matriz):
    linha("REDE DA COLÔNIA - LISTA DE ADJACÊNCIA (vizinho, distância em m)")
    for v in lista_ids():
        vizinhos = ", ".join(f"{nome(u)} ({p} m)" for (u, p) in grafo[v])
        print(f"{nome(v):<26}-> {vizinhos}")

    print("\nMATRIZ DE ADJACÊNCIA (distâncias em m; '.' = sem conexão)")
    ids = lista_ids()
    print("      " + " ".join(f"{i:>4}" for i in ids))
    for a, ida in enumerate(ids):
        celulas = " ".join(f"{(matriz[a][b] if matriz[a][b] else '.'):>4}" for b in range(len(ids)))
        print(f"{ida:>5} {celulas}")
    print(f"\nTotal: {len(ids)} módulos e {len(CONEXOES)} conexões.")


# ---------- Opção 2: consultar módulo ----------
def opcao_consultar():
    linha("CONSULTAR MÓDULO")
    m = escolher_modulo("Qual módulo deseja consultar?")
    d = DADOS[m]
    funcao = [f for (i, _, f) in MODULOS_FIXOS if i == m][0]
    papel = "GERA" if d["consumo"] < 0 else "consome"
    print(f"\nMódulo: {nome(m)} ({m})")
    print(f"  Função              : {funcao}")
    print(f"  Energia             : {papel} {abs(d['consumo'])} kW")
    print(f"  Prioridade          : {d['prioridade']} (de 1 a 5)")
    print(f"  Capacidade armazen. : {d['capacidade']} kWh")
    print(f"  Necessidade de com. : {d['comunicacao']} trocas/hora")
    print(f"  Status operacional  : {d['status']}")


# ---------- Opção 3 e 4: BFS e DFS ----------
def opcao_bfs(grafo):
    linha("EXPLORAÇÃO DA REDE - BFS (Busca em Largura)")
    inicio = escolher_modulo("A partir de qual módulo?")
    print("\nOrdem de visita (módulo - saltos desde a origem):")
    for (v, s) in bfs(grafo, inicio):
        print(f"  {s} salto(s): {nome(v)}")


def opcao_dfs(grafo):
    linha("EXPLORAÇÃO DA REDE - DFS (Busca em Profundidade)")
    inicio = escolher_modulo("A partir de qual módulo?")
    ordem = dfs(grafo, inicio)
    print("\nOrdem de visita:")
    print("  " + " -> ".join(nome(v) for v in ordem))


# ---------- Opção 5: caminho mínimo ----------
def opcao_caminho_minimo(grafo):
    linha("CAMINHO MÍNIMO - DIJKSTRA")
    origem = escolher_modulo("Módulo de ORIGEM:")
    destino = escolher_modulo("Módulo de DESTINO:")
    dist, ant = dijkstra(grafo, origem)
    rota = reconstruir_rota(ant, origem, destino)
    print()
    if not rota:
        print("Não existe rota entre esses módulos.")
    else:
        mostrar_rota(rota, dist[destino], 40)   # 40 kW = potência de referência


# ---------- Opção 6: energia para um módulo ----------
def opcao_energia_para_modulo(grafo):
    linha("ENVIO DE ENERGIA - a partir do Armazenamento de Energia")
    destino = escolher_modulo("Módulo que vai RECEBER energia:")
    if destino == "ARM":
        print("O destino é o próprio armazenamento. Escolha outro módulo.")
        return
    dist, ant = dijkstra(grafo, "ARM")
    rota = reconstruir_rota(ant, "ARM", destino)
    print(f"\nMelhor rota de ARM até {nome(destino)}:")
    if not rota:
        print("  Sem rota disponível!")
        return
    potencia = max(DADOS[destino]["consumo"], 1)
    mostrar_rota(rota, dist[destino], potencia)
    perda = perda_conexao(potencia, dist[destino])
    print(f"  Demanda do módulo: {potencia} kW | Perda estimada na rota: {perda:.2f} kW")


# ---------- Opção 7: conexões críticas ----------
def opcao_criticos(grafo):
    linha("DETECÇÃO DE PONTOS E CONEXÕES CRÍTICOS")
    mod_crit, con_crit = pontos_criticos(grafo, CONEXOES)
    print("Módulos críticos (se falharem, a rede se divide):")
    if mod_crit:
        for v in mod_crit:
            print(f"  - {nome(v)}")
    else:
        print("  Nenhum.")
    print("Conexões críticas (se forem cortadas, a rede se divide):")
    if con_crit:
        for (a, b) in con_crit:
            print(f"  - {nome(a)} <-> {nome(b)}")
    else:
        print("  Nenhuma.")
    if mod_crit or con_crit:
        print("\nRecomendação: criar conexões redundantes (ex.: Comunicação <-> "
              "Laboratório) para eliminar pontos únicos de falha.")


# ---------- Opção 8: simulações ----------
def opcao_simulacao(grafo):
    linha("SIMULAÇÃO OPERACIONAL")
    print("  1. Falha em um módulo")
    print("  2. Corte de uma conexão")
    print("  3. Crescimento do consumo (expansão da colônia)")
    escolha = input("Escolha a simulação: ").strip()

    if escolha == "1":
        falho = escolher_modulo("Qual módulo falhou?")
        print(f"\n>>> {nome(falho)} FORA DE OPERAÇÃO")
        print("Rede continua conectada?",
              "SIM" if conectado(grafo, ignorar={falho}) else "NÃO - rede dividida!")
        dist, _ = dijkstra(grafo, "ARM", ignorar={falho})
        isolados = [v for v in grafo
                    if v != falho and dist[v] == float("inf")]
        if isolados:
            print("Módulos sem energia vinda do armazenamento:")
            for v in isolados:
                print(f"  - {nome(v)} (prioridade {DADOS[v]['prioridade']})")
        else:
            print("Todos os módulos restantes ainda recebem energia.")

    elif escolha == "2":
        print("Escolha as pontas da conexão a ser cortada:")
        a = escolher_modulo("Ponta A:")
        b = escolher_modulo("Ponta B:")
        if not any({a, b} == {x, y} for (x, y, _) in CONEXOES):
            print("Essa conexão não existe.")
            return
        corte = {frozenset((a, b))}
        print(f"\n>>> Conexão {nome(a)} <-> {nome(b)} CORTADA")
        print("Rede continua conectada?",
              "SIM" if conectado(grafo, arestas_removidas=corte) else "NÃO - rede dividida!")
        dist, ant = dijkstra(grafo, "ARM", arestas_removidas=corte)
        for v in lista_ids():
            if v != "ARM":
                texto = f"{dist[v]} m" if dist[v] != float("inf") else "INALCANÇÁVEL"
                print(f"  ARM -> {nome(v):<26} {texto}")

    elif escolha == "3":
        meses = int(ler_numero("Quantos meses simular?", 12))
        c0, g = consumo_total(), geracao_total()
        print(f"\nConsumo inicial: {c0} kW | Geração: {g} kW | Crescimento: "
              f"{TAXA_CRESCIMENTO * 100:.0f}%/mês")
        for t in range(0, meses + 1, 3 if meses > 12 else 1):
            c = c0 * math.exp(TAXA_CRESCIMENTO * t)
            estado = "OK" if c <= g else "DÉFICIT!"
            print(f"  Mês {t:>2}: consumo = {c:7.1f} kW  [{estado}]")
    else:
        print("Opção inválida.")


# ---------- Opção 9: modelagem e otimização ----------
def opcao_modelagem(grafo):
    linha("MODELAGEM MATEMÁTICA E OTIMIZAÇÃO")
    print("MODELO 1 - Perda por conexão:  P_perda = k * d * P^2")
    print("MODELO 2 - Divisão ótima entre duas rotas (derivada = 0)")
    print("MODELO 3 - Crescimento do consumo:  C(t) = C0 * e^(r*t)\n")

    c0, g = consumo_total(), geracao_total()
    t_lim = math.log(g / c0) / TAXA_CRESCIMENTO
    print(f"[Modelo 3] Consumo atual {c0} kW, geração {g} kW, r = {TAXA_CRESCIMENTO}.")
    print(f"           Taxa de variação hoje: C'(0) = {TAXA_CRESCIMENTO * c0:.2f} kW/mês")
    print(f"           A geração se esgota em t = ln(G/C0)/r = {t_lim:.1f} meses -> "
          f"planejar expansão antes disso.\n")

    destino = escolher_modulo("[Modelo 2] Módulo que vai receber energia (origem = ARM):")
    if destino == "ARM":
        print("Escolha um destino diferente da origem.")
        return
    potencia = ler_numero("Potência a enviar em kW", float(max(DADOS[destino]["consumo"], 1)))
    r1, r2 = duas_rotas(grafo, "ARM", destino)
    if not r1:
        print("Sem rota disponível.")
        return
    d1 = distancia_total(grafo, r1)
    perda_unica = perda_conexao(potencia, d1)
    print(f"\nRota principal: {' -> '.join(nome(v) for v in r1)} ({d1} m)")
    print(f"Perda usando só a rota principal: {perda_unica:.4f} kW")

    if r2:
        d2 = distancia_total(grafo, r2)
        R1, R2 = K_PERDA * d1, K_PERDA * d2
        p1 = potencia * R2 / (R1 + R2)          # P1* = P*R2/(R1+R2)
        p2 = potencia - p1
        perda_otima = R1 * p1 ** 2 + R2 * p2 ** 2
        print(f"Rota alternativa: {' -> '.join(nome(v) for v in r2)} ({d2} m)")
        print(f"Divisão ótima: {p1:.2f} kW pela principal e {p2:.2f} kW pela alternativa")
        print(f"Perda com divisão ótima: {perda_otima:.4f} kW")
        ganho = (1 - perda_otima / perda_unica) * 100
        print(f"Redução de perdas: {ganho:.1f}%")
    else:
        print("Não há rota alternativa (conexão crítica) - sem otimização possível.")


# ---------- Opção 10: eficiência operacional ----------
def opcao_eficiencia(grafo):
    linha("ANÁLISE DE EFICIÊNCIA OPERACIONAL")
    c, g = consumo_total(), geracao_total()
    print(f"Geração total      : {g} kW")
    print(f"Consumo total      : {c} kW")
    print(f"Margem de energia  : {g - c} kW ({(g - c) / g * 100:.1f}% da geração)")
    capacidade = sum(d["capacidade"] for d in DADOS.values())
    print(f"Capacidade total   : {capacidade} kWh -> autonomia sem geração: "
          f"{capacidade / c:.1f} h")

    # Distância média de ARM até os módulos consumidores (usa Dijkstra)
    dist, ant = dijkstra(grafo, "ARM")
    consumidores = [v for v in grafo if DADOS[v]["consumo"] > 0 and v != "ARM"]
    media = sum(dist[v] for v in consumidores) / len(consumidores)
    print(f"Distância média ARM -> consumidores: {media:.0f} m")

    # Eficiência de cada rota
    print("\nEficiência de entrega a partir do Armazenamento:")
    for v in consumidores:
        rota = reconstruir_rota(ant, "ARM", v)
        print(f"  {nome(v):<26} {eficiencia_rota(rota, DADOS[v]['consumo']) * 100:5.1f}%")

    # Status
    problemas = [v for v in grafo if DADOS[v]["status"] != "ativo"]
    print("\nMódulos fora do estado 'ativo':",
          ", ".join(nome(v) for v in problemas) if problemas else "nenhum")


# ---------- Opção 11: ESG ----------
def opcao_esg():
    linha("SUSTENTABILIDADE E GOVERNANÇA (ESG)")
    print("Priorização de sistemas críticos (em caso de falta de energia,")
    print("os módulos de maior prioridade são mantidos por último):\n")
    ordem = sorted(DADOS, key=lambda v: (-DADOS[v]["prioridade"], DADOS[v]["consumo"]))
    for v in ordem:
        print(f"  Prioridade {DADOS[v]['prioridade']}: {nome(v)}")

    print("\nPlano de corte em caso de DÉFICIT (do primeiro a ser desligado):")
    corte = sorted([v for v in DADOS if DADOS[v]["consumo"] > 0],
                   key=lambda v: (DADOS[v]["prioridade"], -DADOS[v]["consumo"]))
    deficit = ler_numero("Déficit de energia em kW", 50.0)
    acumulado = 0
    for v in corte:
        if acumulado >= deficit or DADOS[v]["prioridade"] >= 4:
            break
        acumulado += DADOS[v]["consumo"]
        print(f"  Reduzir/desligar {nome(v)}  (-{DADOS[v]['consumo']} kW, "
              f"acumulado {acumulado} kW)")
    if acumulado < deficit:
        print("  Atenção: o déficit exige atuar em módulos vitais - acionar "
              "protocolo de emergência.")

    print("\nCritérios de governança tecnológica:")
    print("  1. Vida humana e suporte vital sempre têm prioridade 5.")
    print("  2. Toda decisão automática deve ser registrada e auditável.")
    print("  3. Expansão só ocorre se houver margem de geração e redundância.")
    print("  4. Rotas de menor perda são preferidas (menos desperdício).")


# =====================================================================
# 6. PROGRAMA PRINCIPAL
# =====================================================================

def menu():
    linha("SIGIC - AURORA SIGER | Gerenciamento da Infraestrutura")
    print(" 1. Visualizar a rede da colônia")
    print(" 2. Consultar módulo")
    print(" 3. Explorar a rede (BFS)")
    print(" 4. Explorar a rede (DFS)")
    print(" 5. Caminho mínimo entre módulos (Dijkstra)")
    print(" 6. Enviar energia do Armazenamento a um módulo")
    print(" 7. Detectar módulos/conexões críticos")
    print(" 8. Simular situações operacionais")
    print(" 9. Modelagem matemática e otimização")
    print("10. Análise de eficiência operacional")
    print("11. Sustentabilidade e governança (ESG)")
    print(" 0. Sair")
    return input("\nEscolha uma opção: ").strip()


def main():
    grafo = construir_lista_adjacencia(CONEXOES)
    matriz = construir_matriz_adjacencia(CONEXOES)
    print("Bem-vindo(a) ao SIGIC! Sistema pronto para operar a colônia.")

    while True:
        opcao = menu()
        if opcao == "1":
            opcao_visualizar(grafo, matriz)
        elif opcao == "2":
            opcao_consultar()
        elif opcao == "3":
            opcao_bfs(grafo)
        elif opcao == "4":
            opcao_dfs(grafo)
        elif opcao == "5":
            opcao_caminho_minimo(grafo)
        elif opcao == "6":
            opcao_energia_para_modulo(grafo)
        elif opcao == "7":
            opcao_criticos(grafo)
        elif opcao == "8":
            opcao_simulacao(grafo)
        elif opcao == "9":
            opcao_modelagem(grafo)
        elif opcao == "10":
            opcao_eficiencia(grafo)
        elif opcao == "11":
            opcao_esg()
        elif opcao == "0":
            print("\nEncerrando o SIGIC. A Aurora Siger segue operando!")
            break
        else:
            print("Opção inválida. Digite um número do menu.")


if __name__ == "__main__":
    main()
