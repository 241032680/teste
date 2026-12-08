import time
from threading import Thread

CICLO = 256 #frames por ciclo de combate
FPS = 50
time_elapsed = 0

def timer(frames, mensagem, efeito): #agenda uma ação sem parar o display
    if not f['gameon'] or f['pendente']: return False
    setflag('pendente', (time_elapsed + max(1, round(frames)), efeito)) #prazo absoluto e callback de conclusão
    setflag('mensagem', mensagem)
    return True

f = {}
def setflag(flag, valor): #seta as flags do jogo
    f[flag] = valor

#randomização
#Xn+1 = (aXn + c) mod mod (segundo a wikipedia)
#foi de uma monstruosidade de 70 linhas pra uma beleza de 12 quando descobri o mundo magico do id()
def lcg(Xn, a, c, m, n): 
    resultados = []
    for _ in range(n):
        Xn = (a * Xn + c) % m
        resultados.append(Xn)
    return resultados

#flags randomizador
rand_called = 0
resetseed = 64

def resetrand():
    setflag('d', 1)
    setflag('a', 42)
    setflag('b', 67)
    setflag('z', 1)

resetrand()

def reset_seed():
    global resetseed, rand_called
    resetseed = rand(reset=2)%64 + rand_called #2 sinaliza chamada interna sem novo reset
    rand_called = 0

def rand(reset = False):
    global rand_called, resetseed
    if rand_called >= resetseed and type(reset) != int: resetrand(); reset = True
    #id() introduz dependência da alocação de objetos; não há seed reproduzível.
    rdm = f['z']
    index = f['a']
    b = f['b']
    d = f['d']
    s = lcg((id(rdm)), (1103515244+d%99999999), (12344+b)%99999, 2**31, 1024)
    index = id(b)%(769) + 255
    setflag('z', (rdm+b) | (d+index))
    setflag('a', (rdm+b) & (d+index))
    setflag('b', (rdm+b) ^ (d+index))
    setflag('d', (id(f)+id(b)) ^ (id(d)+id(index)))
    rand_called += 1
    if reset and type(reset) != int: reset_seed()
    return s[index]

#função seno
pi = 3.141592653589793
def sin(x=rand()): #formula roubada da wikipedia, adaptada
    x = (x + pi)%(2*pi) - pi
    if x > pi/2: x = pi - x
    elif x < -pi/2: x = -pi - x
    y = x**2
    return x*(1 - y/6*(1 - y/20*(1 - y/42*(1 - y/72))))

#controles de jogo
setflag('gameon', True)
setflag('gamewin', False)
setflag('hp', 60) #valores provisórios do MVP
setflag('escudo', 15)
setflag('escudomax', 15)
setflag('ciclos', 1)
setflag('reforços', 0)
setflag('desvio', False)
setflag('mensagem', 'Escolha uma ação.')
setflag('mensagem_inimigos', '')
setflag('mensagem_autoreparo', '')
setflag('mensagem_autotiro', '')
setflag('cor_mensagem', 'ciano')
setflag('mensagem_reforços', '')
setflag('mensagem_overclock', '')
setflag('mensagem_conserto', '')
setflag('info_inimigos', '')
setflag('modoativo', 1)
setflag('velreal', 7)
setflag('posmapa', 0)
setflag('mapaexpandido', False)
setflag('reducao', 0)
setflag('danofront', 0)
setflag('danotorp', 0)
setflag('gamestart', True)
setflag('inv_vis', False)
setflag('decay', 0)
setflag('freeref', 0)
setflag('temporeforços', 0)
setflag('last_time', 0)
setflag('overclock', 0)
setflag('riscoverclock', 0)
setflag('escudomax_old', 0)
setflag('status_overclock', 0)
setflag('pendente', None)
setflag('avarias_vis', False)
setflag('aceleracao', 1)
setflag('manobra', 0)
setflag('numaae', 8)
setflag('numtorpedos', 5)
setflag('autoreparo', 2)
setflag('autotiro', True)

capacidades = {'Propulsor 1': 5, 'Propulsor 2': 5, 'Gerador de Energia': 20, 'Flaps': 5, 'Armazém': 15, 'Torretas': 10}
partes = capacidades.copy() #HP dos componentes
gravidade = dict.fromkeys(partes, 0) #0 íntegro, 1 leve, 2 médio, 3 pesado

#modo de energia: escudo, velocidade, dano frontal, dano torpedo, redução de dano, bônus autoreparo
MODOS = {
    1: (15, 0, 0, 0, 0, 0),
    2: (20, -2, -6, -5, 0, -1),
    3: (13, 3, -4, -5, 2, -1),
    4: (10, -1, 4, 1, -1, -1),
}
nomes_modos = {1: 'Padrão', 2: 'Escudos', 3: 'Propulsores', 4: 'Torretas'}

def atualizar_stats(): #recalcula sem acumular penalidades
    escudo, vel, frontal, torpedo, reducao, reparo = MODOS[f['modoativo']]
    prop = 10 - partes['Propulsor 1'] - partes['Propulsor 2']
    torretas = 10 - partes['Torretas']
    gerador = partes['Gerador de Energia'] > 0
    setflag('escudomax', escudo + 5*int(f['overclock']) if gerador else 0)
    setflag('escudo', min(f['escudo'], f['escudomax']) - int(f['autotiro']))
    v = max(0, 7+vel-prop//2)*f['aceleracao'] #soma as avarias dos propulsores antes de arredondar
    setflag('velreal', int(v * (2 if f['overclock'] else 1) * (1 if gerador else 0.5)) - int(f['autotiro']))
    setflag('danofront', frontal - torretas//2)
    setflag('danotorp', torpedo - torretas//2)
    setflag('reducao', reducao + f['manobra'] - int(f['autotiro']))
    setflag('autoreparo', 2+reparo)

#muda modo de energia
def setmodo(modo):
    if modo not in MODOS: return False
    setflag('modoativo', modo)
    atualizar_stats()
    return True

#inimigo
inimigos = {}
proximo_inimigo = 0
def criarinimigo(tipo):
    global proximo_inimigo
    qthp =      40 if tipo=="medio" else 80   if tipo=="pesado" else 0
    qtesc =      5 if tipo=="medio" else 10   if tipo=="pesado" else 0
    v =       4.56 if tipo=="medio" else 6.66 if tipo=="pesado" else 1.5
    n = proximo_inimigo
    proximo_inimigo += 1
    escudo = max(0, int(10 + qtesc + sin(rand()) * v)) if tipo != "leve" or rand()%2 else 0
    inimigos[f'Inimigo {(n+1)}'] = {
    "tipo": tipo,
    "hp": int(30 + qthp + sin(rand()) * 6.66),
    "escudo": escudo,
    "escudomax": escudo, #capacidade original
    "escudoquebrado": False,
    "marcado_ate": 0,
    "marcado": False,
    "velocidade": 5 if tipo=="medio" else 4 if tipo=="pesado" else 6,
    "posmapa": max(0, min(399, f['posmapa']+int((rand()%36)+(sin(rand())*20))))
    }

#cria inimigos no inicio
def init_inimigos(first=True):
    global proximo_inimigo
    inimigos.clear()
    proximo_inimigo = 0
    if not first: 
        r = int(rand()%5 + 1)
        for _ in range(12):
            if r <= 0.5 or len(inimigos) >= 3: break
            r += 0.75*sin(rand())
            if int(sin(r)*100) %10 in (0, 1, 2, 3): criarinimigo("medio"); r-=(abs(sin(r)))
            elif (sin(r)*100) %10 in (4, 5, 6): criarinimigo("pesado"); r-=(2*(abs(sin(r))))
            elif (sin(r)*100) %10 in (7, 8, 9): criarinimigo("leve"); r-=(0.5*(abs(sin(r))))
    elif first:
        chance = 12
        q = 0
        n = 1
        l, m, p = 0, 0, 0
        o =  (sin(rand()))*4.44
        for _ in range(12):
            if q > abs(o): break
            chance = max(chance, 1)
            for i in range(0, chance):
                if rand()%(i+1) in (1,2,3): criarinimigo("medio"); m += 1; q = l + m + p; break #mais chance de spawnar medios
                if rand()%(i+1) != 0 and l <= (m+p)/2: criarinimigo("leve"); l += 1; n += 0.75
                elif rand()%(i+1) in range (1, 6) and p <= (1.5*m)+(0.75*p): criarinimigo("pesado"); p += 1; n+=2
                elif rand()%(i+1) in (1, 2, 3): criarinimigo("medio"); m += 1; n += 1
            q = l + m + p
            chance -= int(n//max(q,1) + n//2); chance = max(chance, 1)
            #print(chance)
    if len(inimigos) < 3: init_inimigos(first=False)
    if len(inimigos) >9: 
        while len(inimigos) > 9: inimigos.popitem()


map = ['X'] + ['0']*398 + ['D']

for _ in range((rand()%32)+1):
    init_inimigos()

def avançar_nave(vel):
    setflag('posmapa', min(399, max(0, f['posmapa']+int(vel)))) #limite do destino

def avançar_inimigos():
    for inimigo in inimigos.values():
        distancia = f['posmapa'] - inimigo['posmapa']
        vel = inimigo['velocidade']
        inimigo['posmapa'] += max(-vel, min(vel, distancia)) #persegue a nave sem ultrapassar

#divide em linhas o array de casas do mapa
def mapsplit():
    map[:] = ['0']*399 + ['D'] #reconstrói as marcas a partir das posições reais
    for inimigo in inimigos.values():
        if map[inimigo['posmapa']] != 'D': map[inimigo['posmapa']] = 'I'
    map[f['posmapa']] = 'X'
    map_segs = []
    for z in range(0, 20): map_segs.append(map[(20*z):((20*z)+20)])
    return map_segs

#dano do inimigo
def hitnave(intensidade):
    intensidade = intensidade.lower()
    if intensidade == 'leve': dano = rand()%8
    elif intensidade == 'medio': dano = rand()%6 + rand()%4
    else: dano = rand()%6 + rand()%5 + rand()%4
    dano = max(1, dano-f['reducao'])
    if f['desvio']: dano = round(dano - dano/(3+5-partes['Flaps']))
    if f['escudo'] > 0:
        dano = min(f['escudo'], dano)
        setflag('escudo', f['escudo'] - dano)
        return f'Escudo absorveu {dano} de dano'
    dano = min(f['hp'], dano)
    setflag('hp', f['hp'] - dano)
    restante = dano
    nivel = {'leve': 1, 'medio': 2, 'pesado': 3}[intensidade]
    while restante:
        locais = [local for local in partes if partes[local] > 0]
        if not locais: break
        local = locais[rand()%len(locais)]
        perda = min(restante, partes[local])
        partes[local] -= perda
        gravidade[local] = max(gravidade[local], nivel) #prevalece o dano mais grave
        restante -= perda
    if not partes['Gerador de Energia']:
        setflag('overclock', False)
        setflag('riscoverclock', 0)
        setflag('status_overclock', -1)
        setflag('mensagem_overclock', 'Gerador destruído!')
    atualizar_stats()
    return f'Casco recebeu {dano} de dano'

#reduz dano recebido
def desviar():
    if not f['gameon'] or f['pendente']: return False
    setflag('cor_mensagem', 'movimento')
    if f['desvio']:
        setflag('mensagem', 'Desvio já ativo neste ciclo.')
        return False
    def efeito():
        setflag('desvio', True)
        setflag('manobra', min(rand()%4+1, rand()%4+1)) #bônus do próprio desvio
        atualizar_stats()
        setflag('mensagem', f"Desvio ativo: +{f['manobra']} redução de dano e redução de 1/{8-partes['Flaps']}.")
    return timer(CICLO/20 + (5-partes['Flaps'])*CICLO/8, 'Desviando...', efeito)

def acelerar():
    if not f['gameon'] or f['pendente']: return False
    setflag('cor_mensagem', 'acel')
    def efeito():
        v, n = 0, 1
        while rand()%n == 0:
            v += 1/n
            n += 1
        setflag('aceleracao', f['aceleracao']*(1+v))
        atualizar_stats()
        setflag('mensagem', f'Aceleração: x{1+v:.2f}.')
    return timer(CICLO/9 + (10-partes['Propulsor 1']-partes['Propulsor 2'])*CICLO/36, 'Acelerando...', efeito)

def procurar_ponto_fraco(alvo):
    if not f['gameon'] or f['pendente'] or alvo not in inimigos: return False
    setflag('cor_mensagem', 'marca')
    if inimigos[alvo]['marcado']:
        setflag('mensagem', f'{alvo} já possui ponto fraco identificado.')
        return False
    def efeito():
        if alvo not in inimigos: return
        inimigos[alvo]['marcado'] = True
        inimigos[alvo]['marcado_ate'] = f['evento_frame'] + 12*CICLO
        if not inimigos[alvo]['escudo']: inimigos[alvo]['escudoquebrado'] = True
        setflag('mensagem', f'{alvo}: ponto fraco identificado (+4 de dano).')
    return timer(2*CICLO/5, 'Procurando ponto fraco...', efeito)

#muda a distribuição de energia
def energia(modo_energia): #or f['acoes'] <= 0
    if not f['gameon'] or f['pendente']: return False
    setflag('cor_mensagem', 'ciano')
    if modo_energia == f['modoativo']:
        setflag('mensagem', 'Esse modo de energia já está ativo.')
        return False
    if not setmodo(modo_energia): return False
    setflag('mensagem', f"Distribuição de energia: {nomes_modos[modo_energia]}.")
    #consumir_acao()
    return True

#switch do overclock
def flip():
    if not partes['Gerador de Energia'] or f['pendente']: return False
    setflag('overclock', not f['overclock'])
    if not f['overclock']:
        setflag('riscoverclock', 0)
        setflag('mensagem_overclock', '')
    atualizar_stats()
    return True

#toda rodada, verifica a chance de o gerador fritar
def atualizaroverclock():
    if not f['overclock'] or not partes['Gerador de Energia']: return False
    setflag('riscoverclock', f['riscoverclock'] + 1)
    if rand() % 6 < min(f['riscoverclock'], 6):
        setflag('hp', max(0, f['hp']-partes['Gerador de Energia']))
        partes['Gerador de Energia'] = 0
        gravidade['Gerador de Energia'] = 3 #queima do gerador é dano pesado
        setflag('overclock', False)
        setflag('riscoverclock', 0)
        atualizar_stats()
        return True
    if f['riscoverclock'] == 1: setflag('mensagem_overclock', 'Manter o overclock ligado pode fritar seu gerador!')
    if f['riscoverclock'] in (2, 3): setflag('mensagem_overclock', 'Gerador superaquecendo!')
    if f['riscoverclock'] > 3: setflag('mensagem_overclock', 'Gerador praticamente incandescente!')
    return False

def consertar(avaria):
    if not f['gameon'] or f['pendente'] or avaria not in partes: return False
    setflag('cor_mensagem', 'reparo')
    if partes[avaria] == capacidades[avaria]:
        setflag('mensagem', f'{avaria} já está íntegro.')
        return False
    base, divisor = {1: (2,10), 2: (3,6), 3: (5,4)}[gravidade[avaria]] #intensidade definida pelo dano, não pelo jogador
    def efeito():
        cura = base + f['autoreparo']
        n = 2
        while rand()%n == 0:
            cura += base
            n += 1
        cura = min(cura, capacidades[avaria]-partes[avaria])
        partes[avaria] += cura
        if partes[avaria] == capacidades[avaria]: gravidade[avaria] = 0 #reparo completo
        setflag('hp', min(60, f['hp']+cura))
        if partes['Gerador de Energia']:
            setflag('status_overclock', 0)
            if not f['overclock']: setflag('mensagem_overclock', '')
        atualizar_stats()
        setflag('mensagem', f'{avaria}: +{cura} HP.')
    return timer(CICLO/divisor, f'Consertando {avaria}...', efeito)

def recarregar():
    if not f['gameon'] or f['pendente']: return False
    setflag('cor_mensagem', 'recarga')
    if f['numaae'] == 8 and f['numtorpedos'] == 5: setflag('mensagem', 'Munição já carregada.'); return False
    def efeito():
        setflag('numaae', 8)
        setflag('numtorpedos', 5)
        setflag('mensagem', 'Armas recarregadas.')
    return timer(3*CICLO/4, 'Recarregando...', efeito)

#inventario
inv = {}
val = []
def valor():
    val.clear()
    for items in inv: val.append(inv[items])
    return sum(val)

def additem(nome, valor):
    inv[nome.upper()] = valor

itmp = []
#itens temporários:
for x in range(0, 20):
    itmp.append(f'Item {x+1}')
    additem(itmp[x], int(max(12+sin()*1.5, (rand()%40)+sin()*20)))

pagina = 0
intro = []

pag_0 = f'Você é um piloto em um sistema isolado. Sua tripulação não sobreviveu à viagem'
pag_1 = f'Sua nave está em uma zona cercada de Piratas Espaciais. Eles não irão ceder até que sua nave esteja destruída'
pag_2 = f'Um portal de transporte está disponível a 400 klicks de distancia. Alcance-o e você estará a salvo.'
pag_3 = "Ou você pode simplesmente explodir todos eles :)"
intro.append(pag_0); intro.append(pag_1); intro.append(pag_2); intro.append(pag_3)


import curses
from collections import Counter
from dataclasses import dataclass, field
from typing import Callable, List, Optional

#sentinels

BACK = object()   # close this level, return to parent

#data model
@dataclass
class opt:
    label:   str
    submenu: List["opt"]   = field(default_factory=list) #lista fixa ou callback de geração das opções
    action:  Optional[Callable] = None   # (stdscr) → EXIT | BACK | None
    depth:   int = 0

def cor_casco():
    if f['hp'] <= 5: return 16
    elif f['hp'] in range (5, 10): return 17
    elif f['hp'] in range(10, 15):return 18
    elif f['hp'] in range(15, 20): return 19
    elif f['hp'] in range(20, 30): return 20
    elif f['hp'] in range(30, 35): return 21
    elif f['hp'] in range (35, 40): return 22
    elif f['hp'] in range(40, 50): return 23
    return 24

def cor_mapa():
    if f['posmapa'] <= 5: return 16
    elif f['posmapa'] in range (25, 50): return 17
    elif f['posmapa'] in range(50, 75):return 18
    elif f['posmapa'] in range(100, 150): return 19
    elif f['posmapa'] in range(150, 200): return 20
    elif f['posmapa'] in range(200, 250): return 21
    elif f['posmapa'] in range (300, 350): return 22
    elif f['posmapa'] in range(350, 375): return 23
    elif f['posmapa'] > 375: return 24

def cor_escudo():
    if f['escudomax'] > 15: return 28
    elif f['escudomax'] > 13: return 27
    elif f['escudomax'] > 10 : return 26
    elif f['escudomax'] <= 10: return 25

def cor_tiro(tipo):
    tipo = tipo.upper()
    if tipo == 'TORP':
        if not f['danotorp']: return 3
        if f['danotorp'] == 7: return 29
        if f['danotorp'] > 5: return 30 
        if f['danotorp'] > 3: return 31
        if f['danotorp'] > 1: return 32
    elif tipo == 'TORRETA':
        if not f['danofront']: return 3
        if f['danofront'] == 7: return 29
        if f['danofront'] > 5: return 30 
        if f['danofront'] > 3: return 31
        if f['danofront'] > 1: return 32

def cor_munição(tipo):
    tipo = tipo.lower()
    if tipo == "aae":
        if f['numaae'] == 8: return 3
        if f['numaae'] == 7: return 25
        if f['numaae'] == 6: return 26
        if f['numaae'] == 5: return 27
        if f['numaae'] == 4: return 28
        if f['numaae'] == 3: return 29
        if f['numaae'] == 2: return 30
        if f['numaae'] == 1: return 31
    elif tipo == "torp":
        if f['numtorpedos'] == 5: return 3
        if f['numtorpedos'] == 4: return 30
        if f['numtorpedos'] == 3: return 29
        if f['numtorpedos'] == 2: return 32
        if f['numtorpedos'] == 1: return 31

def status_nave():
    escudo, vel, frontal, torpedo, reducao, reparo = MODOS[1]
    tiro_e, tiro_c = (max(1, dano+f['danofront']) for dano in danos['torreta'])
    torp_e, torp_c = (max(1, dano+f['danotorp']) for dano in danos['torpedo'])
    valor_carga = valor()
    return ["STATUS DA NAVE",
        (f"Casco: {f['hp']}/60", cor_casco()),
        (f"Escudo: {f['escudo']}/{f['escudomax']}", cor_escudo(), f['escudomax']-escudo),
        (f"Overclock: {'Ligado' if f['overclock'] else 'Desligado'}", cor_overclock(menu=True)),
        (f"Desvio: {'Ativo' if f['desvio'] else 'Inativo'}", 'verde' if f['desvio'] else 0),
        (f"Energia: {nomes_modos[f['modoativo']]}", 'ciano'),
        (f"Velocidade: {f['velreal']}", 15 if f['cor_mensagem'] == 'acel' and not f['pendente'] else 0, f['velreal']-(7+vel)),
        #(f"Tiro escudo: {tiro_e}", 0, tiro_e-max(1, danos['torreta'][0]+frontal)),
        (f"Dano Torreta: {tiro_c}", cor_tiro('torreta'), tiro_c-max(1, danos['torreta'][1]+frontal)),
        (f"Dano Torpedo: {torp_e}", cor_tiro('torp'), torp_e-max(1, danos['torpedo'][0]+torpedo)),
        #(f"Torp. escudo: {torp_c}", 0, torp_c-max(1, danos['torpedo'][1]+torpedo)),
        (f"Redução dano: {f['reducao']}", 0, f['reducao']-reducao),
        (f"Distância: {399-f['posmapa']}", cor_mapa()),
        (f"Munição Torr: {f['numaae']}/8", cor_munição('aae')),
        (f"Munição Torp: {f['numtorpedos']}/5", cor_munição('torp')),
        (f"Autoreparo: {f['autoreparo']}", 0, f['autoreparo']-(2+reparo)),
        f"Valor de Carga: {valor_carga}"]

def mostrar_status(stdscr, items, mostrar_delta=False):
    items = [(item, 0, 0) if not isinstance(item, tuple) else (*item, 0) if len(item) == 2 else item for item in items] #texto, cor, delta opcional
    h,w = stdscr.getmaxyx()
    if h < 29: items = [item for item in items if not item[0].startswith(('Rodada:', 'Autoreparo:', 'Valor de Carga:', 'Overclock:'))] #HUD compacto
    largura = max(len(text)+len(f" {delta:+d}" if mostrar_delta and delta else "") for text, _, delta in items)+2
    x = 1
    stdscr.addstr(1, x, "┌" + "─" * largura + "┐")
    for i, (text, cor_linha, delta) in enumerate(items):
        stdscr.addstr(2+i, x, "|" + " "*largura + "|") #bordas sem cor
        stdscr.addstr(2+i, x+1, " " + text, cor(cor_linha))
        if mostrar_delta and delta: stdscr.addstr(2+i, x+2+len(text), f" {delta:+d}", cor(7 if delta < 0 else 8)) #só o delta recebe a cor
    stdscr.addstr(2 + len(items), x, "└" + "─" * largura + "┘")

def mostrar_inimigos(stdscr, items):
    if not items: return
    y, x = stdscr.getmaxyx()
    linhas = ['INIMIGOS']
    for nome, inimigo in items.items():
        linhas.append(f"{nome} ({inimigo['tipo']})" + (' *' if inimigo['marcado'] else ''))
        linhas.append(f"HP:{inimigo['hp']} Esc:{inimigo['escudo']} Pos:{inimigo['posmapa']}")
    largura = max(len(text) for text in linhas)+2
    w = x-largura-3
    stdscr.addstr(1, w, "┌" + "─"*largura + "┐")
    limite = max(1, (y-13)//2)*2+1
    if len(linhas) > limite: linhas = linhas[:limite-1] + [f"+{(len(linhas)-limite+1)//2} inimigos"]
    for i, text in enumerate(linhas): 
        atributo = cor("marca")|curses.A_BOLD if text.endswith(" *") else curses.A_BOLD if text.startswith("Inimigo") else 0
        stdscr.addstr(2+i, w, "│ " + " "*(largura-2) + " │")
        stdscr.addstr(2+i, w+2, text, atributo)
    stdscr.addstr(2+len(linhas), w, "└" + "─"*largura + "┘")


menu_inputs = ["SETAS: Mover | ENTER: OK |ESC: Voltar| P: Som | DEL/F12: Sair| M: Mapa | I: Invent. | S: Status | O: Overclock | R: Recarga | C: Conserto | E: Energia | D: Desviar | A: Acelerar | V: Pr.Vuln. | G: Autotiro"]
def mostrar_inputs(stdscr, items):
    y, x = stdscr.getmaxyx()
    #Os atalhos ocupam até duas linhas, sem cortar comandos em terminais menores.
    atalhos = items[0].split(' | ')
    sep = ' | ' if len(items[0]) <= x-2 else '|'
    if sep == '|': atalhos = [atalho.replace(': ', ':') for atalho in atalhos]
    linha, row = '', y-2
    for atalho in atalhos:
        if linha and len(linha+sep+atalho) > x-2:
            stdscr.addstr(row, 1, linha)
            row += 1
            linha = ''
        linha += (sep if linha else '')+atalho
    stdscr.addstr(row, 1, linha)
    stdscr.addstr(y-10, 1, f['mensagem'][:x-2], cor(f['cor_mensagem']))
    stdscr.addstr(y-7, 1, f['mensagem_autoreparo'][:x-2], cor('reparo'))
    stdscr.addstr(y-12, 1, f['mensagem_autotiro'][:x-2], cor(33))
    stdscr.addstr(y-8, 1, f['mensagem_inimigos'][:x-2], cor('amarelo'))
    stdscr.addstr(y-11, 1, f['mensagem_reforços'][:x-2], cor_reforços())
    stdscr.addstr(y-12, 1, f['mensagem_overclock'][:x-2], cor_overclock())
    barra = barra_timer()
    stdscr.addstr(y-6, 1, barra[:x-2], cor_timer())

#tempo de rodada
def barra_timer():
    blocks = max(0, min(64, 64 - (time_elapsed - f['last_time'])//4))
    setflag('blocks', blocks)
    return "*"*blocks

def cor_timer():
    if f['blocks'] > 40: return cor('ciano')
    elif f['blocks'] > 32: return cor('verde')
    elif f['blocks'] > 16: return cor('amarelo')
    else: return cor('vermelho')

def cor_overclock(menu=False):
    if menu:  
        if f['status_overclock'] == -1: return 16 #vermelho escuro
        #if not f['overclock']: return 0
        if f['riscoverclock'] in (1, 2): return 5
        if f['riscoverclock'] in (3, 4): return 2
        if f['overclock']: return 3
        if f['riscoverclock'] > 4: return 4
        return 0
    atributo = cor("vermelho") | (curses.A_BOLD)
    if f['status_overclock'] == -1: return atributo
    if not f['overclock']: return 0
    if f['riscoverclock'] in (1, 2): return cor('amarelo')
    if f['riscoverclock'] in (3, 4): return cor('vermelho')
    if f['riscoverclock'] > 4: return atributo
    return 1

def mostrar_mapa(stdscr, items):
    h, w = stdscr.getmaxyx()
    posicoes = Counter(i["posmapa"] for i in inimigos.values())
    linha_atual = f['posmapa']//20
    linhas = range(20) if f['mapaexpandido'] else (linha_atual,)
    passo = 2 if w >= 112 or f['mapaexpandido'] else 1
    x = (w-(4+20*passo))//2
    stdscr.addstr(0, x, f'MAPA {linha_atual+1}/20 (M)')
    for y, line in enumerate(linhas, 1):
        stdscr.addstr(y, x, f'{line+1:2d}|')
        for i, text in enumerate(items[line]):
            pos = line*20+i
            atributo = cor(text) | (curses.A_BOLD if posicoes[pos] > 1 else 0)
            if text in ('X','D') and posicoes[pos]: atributo |= curses.A_UNDERLINE
            stdscr.addstr(y, x+3+passo*i, text, atributo)

def cor(text):
    cores = {"P": 1, "I": 2,"X": 3,"D": 4,"VERMELHO": 2,"VERDE": 4,"AMARELO": 5,"CIANO": 6, "TORRETA": 9, "TORPEDO": 10, "MARCA": 11, "REPARO": 12, "MOVIMENTO": 13, "RECARGA": 14, "ACEL": 15,}
    return curses.color_pair(text if isinstance(text, int) else cores.get(str(text).upper(), 0))


def cor_reforços():
    if f['temporeforços'] == 1: return cor('vermelho')
    if f['temporeforços'] < 3: return cor('amarelo')
    if f['temporeforços'] >=3: return cor('verde')

def mostrar_inventario(stdscr, items):
    h, w = stdscr.getmaxyx()
    x = max(1, w//2-12)
    y = 3
    if not f['inv_vis']: return y
    linhas = [f'{nome}: {valor} cr' for nome, valor in items.items()]
    limite = max(0, h-16-(8 if f['avarias_vis'] else 0))
    if limite < 1:
        stdscr.addstr(y, x, f'Inventário: {len(items)} itens')
        return y+1
    if len(linhas) > limite:
        linhas = linhas[:max(0,limite-1)] + [f'+{len(linhas)-max(0,limite-1)} itens'] if limite else []
    largura = max(12, max((len(text) for text in linhas), default=0))
    stdscr.addstr(y, x, '┌'+'─'*largura+'┐')
    for i, text in enumerate(linhas): stdscr.addstr(y+1+i, x, '|'+text.ljust(largura)+'|')
    y += len(linhas)+1
    stdscr.addstr(y, x, '└'+'─'*largura+'┘')
    return y+1

def mostrar_avarias(stdscr, y):
    if not f['avarias_vis']: return
    h, w = stdscr.getmaxyx()
    linhas = [f'{nome}: {hp}/{capacidades[nome]}' for nome,hp in partes.items()]
    largura = max(len(text) for text in linhas)
    x = max(1, w//2-largura//2-1)
    y = min(y, h-19) #reserva as seis linhas
    stdscr.addstr(y, x, '┌'+'─'*largura+'┐')
    for i, (nome, text) in enumerate(zip(partes, linhas)):
        stdscr.addstr(y+1+i, x, '|'+text.ljust(largura)+'|')
        stdscr.addstr(y+1+i, x+1, text, cor('vermelho' if partes[nome] == 0 else 'amarelo' if partes[nome] < capacidades[nome] else 'verde'))
    stdscr.addstr(y+7, x, '└'+'─'*largura+'┘')

def draw_extras(stdscr, mostrar_delta=False):
    h,w = stdscr.getmaxyx()
    if f['mapaexpandido']: #mapa completo sem sobrepor os painéis
        mostrar_mapa(stdscr, mapsplit())
        stdscr.addstr(h-3, 1, f['mensagem'][:w-2], cor(f['cor_mensagem']))
        stdscr.addstr(h-2, 1, barra_timer()[:w-2], cor_timer())
        controles = 'M/F2: Voltar ao jogo | DEL/F12: Sair'
        stdscr.addstr(h-1, 1, controles)
        if f['mensagem_autoreparo']:
            if h >= 25: stdscr.addstr(h-4, 1, f['mensagem_autoreparo'][:w-2], cor('reparo'))
            else:
                reparo = f['mensagem_autoreparo']
                if len(reparo) > w-len(controles)-5: reparo = reparo.split(' | ')[0]
                stdscr.addstr(h-1, len(controles)+4, reparo[:w-len(controles)-5], cor('reparo'))
        return
    mostrar_status(stdscr, status_nave(), mostrar_delta)
    mostrar_inimigos(stdscr, inimigos)
    mostrar_inputs(stdscr, menu_inputs)
    mostrar_mapa(stdscr, mapsplit())
    mostrar_avarias(stdscr, mostrar_inventario(stdscr, inv))

def draw_extras_energia(stdscr):
    draw_extras(stdscr, True) #draw_extras com deltas de valor

def draw_menu_horizontal(stdscr, items, selected, draw_extras=None):
    stdscr.erase()
    h,w = stdscr.getmaxyx()
    if draw_extras: draw_extras(stdscr)
    if not f['mapaexpandido']:
        x,y = 1,h-5
        cores = {'Desviar': 'movimento', 'Torreta': 'torreta', 'Torpedo': 'torpedo', 'Procurar Ponto Fraco': 'marca', 'Energia': 'ciano', 'Acelerar': 'acel', 'Reparo': 'reparo', 'Recarregar': 'recarga'}
        for idx,item in enumerate(items):
            bw = len(item.label)+2
            if x+bw >= w: x,y = 1,y+3
            stdscr.addstr(y, x, '┌'+'─'*(bw-2)+'┐')
            stdscr.addstr(y+1, x, '│')
            stdscr.addstr(y+1, x+1, item.label, curses.color_pair(1) if idx == selected else cor(cores.get(item.label, 0)))
            stdscr.addstr(y+1, x+bw-1, '│')
            stdscr.addstr(y+2, x, '└'+'─'*(bw-2)+'┘')
            x += bw+1
    stdscr.refresh()

def draw_menu_vertical(stdscr, items, selected, draw_extras=None):
    stdscr.erase()
    h,w = stdscr.getmaxyx()
    if draw_extras: draw_extras(stdscr)
    if not f['mapaexpandido']:
        limite = max(1,h-15)
        inicio = max(0, selected-limite+1)
        visiveis = items[inicio:inicio+limite]
        largura = min(w-4, max(len(item.label)+2 for item in visiveis))
        x = (w-largura)//2
        y = max(3, h-12-len(visiveis))
        for idx,item in enumerate(visiveis, inicio):
            label = ('▶ ' if item.submenu else '  ')+item.label
            stdscr.addstr(y+idx-inicio, x, label[:largura].ljust(largura), curses.color_pair(1) if idx == selected else 0)
    stdscr.refresh()

def run_menu(stdscr, items, layout="vertical", draw_extras=draw_extras_energia): #roda em loop constantemente, atualiza o display
    current = 0
    if layout == "horizontal":
        draw, anterior, proximo = draw_menu_horizontal, curses.KEY_LEFT, curses.KEY_RIGHT
    else:
        draw, anterior, proximo = draw_menu_vertical, curses.KEY_UP, curses.KEY_DOWN
    while f['gameon']:
        processar_tempo() #ciclos e ações na thread principal
        if not f['gameon']: break
        h,w = stdscr.getmaxyx()
        if h < 24 or w < 80: #evita escrever fora do terminal
            stdscr.erase()
            stdscr.addstr(0, 0, 'Terminal mínimo: 80x24'[:max(0,w-1)])
            stdscr.refresh()
            if stdscr.getch() in (curses.KEY_DC, curses.KEY_F12): return escape_seq()
            continue
        draw(stdscr, items, current, draw_extras)
        bloqueado = bool(f['pendente']) #registra o bloqueio antes de receber o input
        key = stdscr.getch()
        if key in (curses.KEY_F12, curses.KEY_DC): return escape_seq()
        if bloqueado: continue #descarta comandos durante a ação
        if f['mapaexpandido'] and key not in (ord('m'), ord('M'), curses.KEY_F2): continue
        if key == anterior and current > 0: current -= 1
        elif key == proximo and current < len(items)-1: current += 1
        elif key in (curses.KEY_ENTER, 10, 13):
            item = items[current]
            if item.submenu:
                submenu = item.submenu() if callable(item.submenu) else item.submenu
                if submenu: run_menu(stdscr, submenu, draw_extras=draw_extras)
            elif item.action:
                result = item.action(stdscr)
                if result is BACK or (result is True and layout == "vertical"): return BACK
        elif key in (ord("m"), ord("M"), curses.KEY_F2): setflag('mapaexpandido', not f['mapaexpandido'])
        elif key in (ord("i"), ord("I"), curses.KEY_F3): setflag('inv_vis', not f['inv_vis'])
        elif key in (27, ord("x"), ord("X")) and layout == "vertical": return BACK
        elif key == curses.KEY_F12 or key == curses.KEY_DC: return escape_seq()
        elif key in (ord("o"), ord("O")): flip()
        elif key in (ord("s"), ord("S")): setflag('avarias_vis', not f['avarias_vis'])
        elif key in (ord("r"), ord("R")): recarregar()
        elif key in (ord("c"), ord("C")): run_menu(stdscr, listar_reparos(), draw_extras=draw_extras)
        elif key in (ord("v"), ord("V")): run_menu(stdscr, listar_inimigos('ponto_fraco'), draw_extras=draw_extras)
        elif key in (ord("e"), ord("E")): run_menu(stdscr, listar_energia(), draw_extras=draw_extras)
        elif key in (ord("d"), ord("D")): desviar()
        elif key in (ord("a"), ord("A")): acelerar()
        elif key in (ord("t"), ord("T")): run_menu(stdscr, listar_inimigos("torreta"), draw_extras=draw_extras)
        elif key in (ord('y'), ord("Y")): run_menu(stdscr, listar_inimigos("torpedo"), draw_extras=draw_extras)
        elif key in (ord('g'), ord("G")): setflag('autotiro', not f['autotiro'])
        elif key in (ord('p'), ord("P")):
            global audio 
            setflag('audiotocando', not f['audiotocando']);
            if not f['audiotocando']: parar_audio(audio)
            elif f['audiotocando']: audio = tocar_audio(str(diretorio / 'Engines_Failing.wav')) 
        if not inimigos:
            setflag('gamewin', True)
            setflag('gameon', False)

#game actions
def escape_seq(stdscr=None): #sai do jogo
    setflag('gameon', False)

def listar_inimigos(opçao):
    lista = []
    for nome in inimigos:
        if opçao == 'ponto_fraco':
            lista.append(opt(nome, action=lambda s, alvo=nome: procurar_ponto_fraco(alvo)))
        else:
            lista.append(opt(nome, action=lambda s, tipo=opçao, alvo=nome: atirar(tipo, alvo)))
    lista.append(opt("Voltar", action=lambda s: BACK))
    return lista

menu_energia =        (opt("Distribuição Padrão", action=lambda s, modo_energia=1: energia(modo_energia)),
        opt("Divergir Para Escudos", action=lambda s, modo_energia=2: energia(modo_energia)),
        opt("Divergir Para Propulsores", action=lambda s, modo_energia=3: energia(modo_energia)),
        opt("Divergir Para Torretas", action=lambda s, modo_energia=4: energia(modo_energia)),
        opt("Voltar", action=lambda s: BACK))

def listar_energia():
    lista = []
    for modo in menu_energia:
        lista.append(modo)
    return lista

def listar_reparos():
    lista = []
    for nome in partes:
        if partes[nome] < capacidades[nome]:
            lista.append(opt(nome, action=lambda s, local=nome: consertar(local)))
    lista.append(opt('Voltar', action=lambda s: BACK))
    return lista

danos = {'torreta': (8,16), 'torpedo': (24,5)} #escudo, casco
def atirar(tipo, alvo):
    if not f['gameon'] or f['pendente'] or alvo not in inimigos or tipo not in danos: return False
    setflag('cor_mensagem', 'torreta' if tipo == 'torreta' else 'torpedo')
    municao = 'numaae' if tipo == 'torreta' else 'numtorpedos'
    if not f[municao]:
        setflag('mensagem', 'Sem munição. Aperte R para recarregar.')
        return False
    def efeito():
        if alvo not in inimigos: return
        inimigo = inimigos[alvo]
        escudo = inimigo['escudo'] > 0
        bonus = f['danofront'] if tipo == 'torreta' else f['danotorp']
        dano = max(1, danos[tipo][0 if escudo else 1] + bonus + 4*inimigo['marcado'])
        parte = 'escudo' if escudo else 'hp'
        dano = min(dano, inimigo[parte])
        inimigo[parte] -= dano
        f[municao] -= 1
        if escudo and not inimigo['escudo'] and inimigo['marcado']: inimigo['escudoquebrado'] = True
        msg = f"{alvo}: {dano} de dano no {'escudo' if escudo else 'casco'}."
        if inimigo['hp'] == 0:
            inimigos.pop(alvo)
            msg += ' Destruído!'
        setflag('mensagem', msg)
    return timer(CICLO/(15 if tipo == 'torreta' else 12)+(10-partes['Torretas'])*CICLO/15, 'Mirando...', efeito)


#menu tree
MENU = [opt("Desviar", action=lambda s: desviar()),
    opt("Torreta", submenu=lambda: listar_inimigos('torreta')),
    opt("Torpedo", submenu=lambda: listar_inimigos('torpedo')),
    opt("Procurar Ponto Fraco", submenu=lambda: listar_inimigos('ponto_fraco')),
    opt("Energia", submenu=lambda: listar_energia()),
    opt("Acelerar", action=lambda s: acelerar()),
    opt("Reparo", submenu=listar_reparos),
    opt("Recarregar", action=lambda s: recarregar()),
    opt("Inventário", action=lambda s: setflag('inv_vis', not f['inv_vis']))]

#roda toda rodada, determina chance de novos inimigos spawnarem
def reforços():
        np = 1
        if 'pesado' not in [inimigos[inimigo]['tipo'] for inimigo in inimigos]: np = 2
        nm = [inimigos[inimigo]['tipo'] for inimigo in inimigos]
        if len(nm) < 4: np += 1.5
        ciclos = f['ciclos']
        ra = (np+16)* f['ciclos']//max(1,len(inimigos))
        odd_reforços = max(255 - ciclos - ra, 1)
        if f['temporeforços']: return f['reforços']
        setflag('reforços', 0)
        rb = 0
        for tentativas in range(1, ciclos):
            rc = rand()%max(odd_reforços - rb//3, 1)
            qtd = max(1,int(np*(2 + tentativas)))
            if rc > rb + ra//16: 
                continue
            setflag('reforços', min(f['reforços'] + 1, 9))
            setflag('temporeforços', max(int((rand()%qtd) - f['ciclos']%f['reforços'] - ra - rb), 3))
            rb += (1*np)
        setflag('mensagem_reforços', f'{f['reforços']} reforços chegando em {f['temporeforços']} rodadas!')
        setflag('reforços', min(f['reforços'], max(0,20-len(inimigos))))
        return f['reforços']

def eor(): #processa fim do ciclo na thread principal
    if not f['gameon']: return
    hp, escudo = f['hp'], f['escudo']
    setflag('mensagem_autoreparo', '')
    if atualizaroverclock():
        setflag('mensagem_overclock', 'Overclock fritou o gerador de energia!')
        setflag('status_overclock', -1)
    for inimigo in inimigos.values():
        if f['hp'] <= 0: break
        capacidade = inimigo['escudomax']
        #inimigo marcado e escudo quebrado: não regenera; inimigo sem escudo: não regenera
        pode_regenerar = not (inimigo['marcado'] and (inimigo['escudoquebrado'] or not inimigo['escudo']))
        if pode_regenerar and inimigo['escudo'] < capacidade and not inimigo['marcado'] and rand()%3 == 0: 
            #1/3 chance de regenerar 100% ao inves de atacar
            inimigo['escudo'] = capacidade #recarrega em vez de disparar
        else: #ataca e regenera 50% (25 se marcado)
            hitnave(inimigo['tipo'])
            if pode_regenerar:
                cura = (capacidade+3)//4 if inimigo['marcado'] else (capacidade+1)//2
                inimigo['escudo'] = min(capacidade, inimigo['escudo']+cura)
    msg = f"C{f['ciclos']}: {hp-f['hp']} dano casco, {max(0,escudo-f['escudo'])} escudo."
    if f['hp'] <= 0:
        setflag('gameon', False)
        setflag('mensagem_inimigos', msg)
        return
    if partes['Gerador de Energia']:
        setflag('escudo', f['escudomax'])
        msg += ' Escudo regenerado.'
        if not f['overclock']: setflag('mensagem_overclock', '')
    for _ in range(15-partes['Armazém']):
        if inv and rand()%15 == 0: inv.pop(tuple(inv)[rand()%len(inv)])
    avançar_nave(f['velreal'])
    avançar_inimigos()
    if f['posmapa'] == 399:
        setflag('gamewin', True)
        setflag('gameon', False)
    b = f['autoreparo'] #HP do casco é separado do HP dos componentes
    hp_antes, partes_antes = f['hp'], sum(partes.values())
    for local in partes:
        partes[local] = min(capacidades[local], partes[local]+b)
        if partes[local] == capacidades[local]: gravidade[local] = 0 #autoreparo completo
    setflag('hp', min(60, f['hp']+b)) #casco cura b apenas uma vez
    setflag('mensagem_autoreparo', f"Autoreparo: +{f['hp']-hp_antes} HP casco | +{sum(partes.values())-partes_antes} HP componentes")
    setflag('desvio', False)
    setflag('aceleracao', 1)
    setflag('manobra', 0)
    if partes['Gerador de Energia'] and f['status_overclock'] == -1:
        setflag('status_overclock', 0)
        setflag('mensagem_overclock', 'Autoreparo reativou o gerador. Escudo volta no próximo ciclo.')
    atualizar_stats()
    setflag('mensagem_inimigos', msg)
    setflag('ciclos', f['ciclos']+1)
    if f['cor_mensagem'] == 'acel': setflag('cor_mensagem', 0); setflag('mensagem', '')
    if f['cor_mensagem'] == 'reparo': setflag('mensagem', '')
    setflag('mensagem_autotiro', '')
    if f['autotiro']: 
        alvos = []
        for inimigo in inimigos: alvos.append(inimigo)
        alvotiro = rand()%len(alvos)
        setflag('mensagem_autotiro', f'{alvos[alvotiro] }')
        try: 
            atirar('aae', alvos[alvotiro])
            setflag('mensagem_autotiro', f'{alvos[alvotiro]} acertado pela torreta automática!')
        except:
            alvotiro = alvotiro -1; alvotiro = min(0, alvotiro)
            setflag('mensagem_autotiro', 'Torreta automática falhou!')
    if not f['gameon']: return

    #reforços    
    if len(inimigos) < 18: reforços()

    def tipo_reforço():
        t = min(f['ciclos']//50, 5)
        if not (rand() % ((f['ciclos']%(6 - t))+1)): return "pesado"
        elif not (rand() % ((f['ciclos']%(7 -t))+1)): return "medio"
        return "leve"

    if not f['temporeforços']: setflag('mensagem_reforços', ' ')
    elif f['temporeforços']: 
        setflag('temporeforços', f['temporeforços'] - 1)
        if f['temporeforços'] == 0:
            for qtdref in range(0, f['reforços']): 
                if len(inimigos) < 20: criarinimigo(tipo_reforço())
            refmsg = "Os reforços estão aqui!"
        elif f['temporeforços']:
            refmsg = f'{f['reforços']} reforços chegando em {f['temporeforços']} rodadas!'
        setflag('mensagem_reforços', refmsg)

def increment(): #thread do relógio, não altera jogo nem curses
    global time_elapsed
    inicio = time.monotonic()
    while f['gameon']:
        time_elapsed = int((time.monotonic()-inicio)*FPS)
        time.sleep(1/FPS)

def processar_tempo():
    atual = time_elapsed #uma leitura do relógio para ordenar os eventos vencidos
    while f['gameon']:
        proximo = f['last_time']+CICLO
        pendente = f['pendente']
        evento = min(proximo, pendente[0]) if pendente else proximo
        if evento > atual: break
        setflag('evento_frame', evento)
        for inimigo in inimigos.values():
            if inimigo['marcado'] and inimigo['marcado_ate'] <= evento:
                inimigo['marcado'] = False
                inimigo['escudoquebrado'] = False
        if pendente and pendente[0] <= proximo: #em caso de empate, a ação precede o ciclo
            setflag('pendente', None)
            pendente[1]() #conclui a ação
        else:
            setflag('last_time', proximo)
            eor()
        if not inimigos and f['hp'] > 0:
            setflag('gamewin', True)
            setflag('gameon', False)
    for inimigo in inimigos.values():
        if inimigo['marcado'] and inimigo['marcado_ate'] <= atual:
            inimigo['marcado'] = False
            inimigo['escudoquebrado'] = False

#entry point
def main(stdscr): #ponto de entrada do curses, que desenha o display
    curses.curs_set(0)
    curses.noecho()
    stdscr.keypad(True)
    curses.typeahead(-1)
    curses.set_escdelay(25) #desativado pq Windows n roda
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_WHITE)
    curses.init_pair(2, curses.COLOR_RED, -1)
    curses.init_pair(3, 118 if curses.COLORS > 118 else curses.COLOR_CYAN, -1)
    curses.init_pair(4, curses.COLOR_GREEN, -1)
    curses.init_pair(5, curses.COLOR_YELLOW, -1)
    curses.init_pair(6, curses.COLOR_CYAN, -1)
    curses.init_pair(7, 126 if curses.COLORS > 126 else curses.COLOR_RED, -1) #delta negativo
    curses.init_pair(8, 29 if curses.COLORS > 29 else curses.COLOR_GREEN, -1) #delta positivo
    curses.init_pair(9, 141 if curses.COLORS > 117 else curses.COLOR_CYAN, -1) #torreta
    curses.init_pair(10, 208 if curses.COLORS > 208 else curses.COLOR_YELLOW, -1) #torpedo
    curses.init_pair(11, 177 if curses.COLORS > 177 else curses.COLOR_MAGENTA, -1) #marcação
    curses.init_pair(12, 84 if curses.COLORS > 84 else curses.COLOR_GREEN, -1) #reparo
    curses.init_pair(13, 220 if curses.COLORS > 220 else curses.COLOR_YELLOW, -1) #movimento
    curses.init_pair(14, 228 if curses.COLORS > 228 else curses.COLOR_YELLOW, -1) #recarga
    curses.init_pair(15, 155 if curses.COLORS > 155 else curses.COLOR_BLUE, -1) #aceleração
    curses.init_pair(16, 161 if curses.COLORS > 161 else curses.COLOR_RED, -1) #casco
    curses.init_pair(17, 197 if curses.COLORS > 197 else curses.COLOR_RED, -1) #casco
    curses.init_pair(18, 203 if curses.COLORS > 203 else curses.COLOR_RED, -1) #casco
    curses.init_pair(19, 215 if curses.COLORS > 215 else curses.COLOR_YELLOW, -1) #casco
    curses.init_pair(20, 221 if curses.COLORS > 221 else curses.COLOR_YELLOW, -1) #casco
    curses.init_pair(21, 155 if curses.COLORS > 155 else curses.COLOR_YELLOW, -1) #casco
    curses.init_pair(22, 71 if curses.COLORS > 71 else curses.COLOR_GREEN, -1) #casco
    curses.init_pair(23, 29 if curses.COLORS > 29 else curses.COLOR_GREEN, -1) #casco
    curses.init_pair(24, 24 if curses.COLORS > 24 else curses.COLOR_GREEN, -1) #casco
    curses.init_pair(25, 109 if curses.COLORS > 109 else curses.COLOR_CYAN, -1) #escudo
    curses.init_pair(26, 110 if curses.COLORS > 110 else curses.COLOR_BLUE, -1) #escudo
    curses.init_pair(27, 111 if curses.COLORS > 111 else curses.COLOR_BLUE, -1) #escudo
    curses.init_pair(28, 105 if curses.COLORS > 105 else curses.COLOR_MAGENTA, -1) #escudo
    curses.init_pair(29, 233 if curses.COLORS > 233 else curses.COLOR_GREEN, -1) #escudo
    curses.init_pair(30, 61 if curses.COLORS > 61 else curses.COLOR_YELLOW, -1) #escudo
    curses.init_pair(31, 131 if curses.COLORS > 131 else curses.COLOR_RED, -1) #escudo
    curses.init_pair(32, 179 if curses.COLORS > 179 else curses.COLOR_BLACK, -1) #escudo
    curses.init_pair(33, 191 if curses.COLORS > 191 else curses.COLOR_MAGENTA, -1) #autotiro
    global pagina
    while f['gamestart']:
        stdscr.erase()
        h,w = stdscr.getmaxyx()
        msg = intro[pagina]
        stdscr.addstr(h//2, max(0,(w-len(intro[pagina]))//2), msg[:max(0,w-1)])
        stdscr.refresh()
        stdscr.getch()
        pagina += 1
        if pagina > 3: setflag('gamestart', False)
    thread = Thread(target=increment, daemon=True)
    thread.start()
    stdscr.timeout(20)
    try: 
        run_menu(stdscr, MENU, layout="horizontal", draw_extras=draw_extras_energia)
    finally:
        setflag('gameon', False)
        thread.join()
        stdscr.timeout(-1)        
    if f['gamewin'] or f['hp'] <= 0:
        stdscr.erase()
        h,w = stdscr.getmaxyx()
        setflag('mapaexpandido', False)
        if h >= 24 and w >= 80: draw_extras_energia(stdscr)
        win = f'Você conseguiu alcançar o portal! {valor()} créditos sobreviveram à viagem.'
        cabum = f'Você derrotou todos os piratas! {valor()} créditos sobreviveram à viagem.'
        msg = (win if inimigos else cabum) if f['gamewin'] else 'DERROTA! Sua nave foi destruída.'
        stdscr.addstr(h//2, max(0,(w-len(msg))//2), msg[:max(0,w-1)])
        stdscr.refresh()
        fim = time.monotonic()+10
        stdscr.timeout(100)
        while time.monotonic() < fim:
            if stdscr.getch() in (curses.KEY_DC, curses.KEY_F12): break

import sys
import subprocess
from shutil import which

if sys.platform == 'win32':
    import winsound

def tocar_audio(arquivo):
    if sys.platform == 'win32':
        winsound.PlaySound(arquivo, winsound.SND_FILENAME | winsound.SND_ASYNC)
        return None

    player = which('paplay') or which('pw-play') or which('aplay')
    if player:
        return subprocess.Popen([player, arquivo],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL)
    return None


def parar_audio(audio):
    if sys.platform == 'win32':
        winsound.PlaySound(None, 0)
    elif audio is not None and audio.poll() is None:
        audio.terminate()
        audio.wait()

#informa o path do arquivo da musica independente do os
from pathlib import Path
diretorio = Path(__file__).resolve().parent
print(diretorio)

if __name__ == '__main__':
    audio = tocar_audio(str(diretorio / 'Engines_Failing.wav'))
    setflag('audiotocando', True)
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    finally:
        if f['audiotocando']: parar_audio(audio)
