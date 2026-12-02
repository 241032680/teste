import time
from threading import Thread

def timer(frames):
    while frames:
        secs, totframes = divmod(frames, 50)
        timer = str(f'{secs, totframes}')
        time.sleep((1/50))
        frames -= 1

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
    resetseed = rand(reset=2)%64 + rand_called
    rand_called = 0

def rand(reset = False):
    global rand_called, resetseed
    if rand_called >= resetseed and type(reset) != int: resetrand(); reset = True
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
setflag('escudomax', 20)
setflag('ciclos', 1)
setflag('reforços', 0)
setflag('desvio', False)
setflag('mensagem', 'Escolha uma ação.')
setflag('mensagem_inimigos', '')
setflag('mensagem_reforços', '')
setflag('mensagem_overclock', '')
setflag('mensagem_conserto', '')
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
#modo de energia: escudo, velocidade, dano frontal, dano torpedo, redução de dano
MODOS = {
    1: (15, 0, 0, 0, 0),
    2: (20, -2, -6, -5, 0),
    3: (13, 3, -4, -5, 2),
    4: (10, -1, 4, 1, -1),
}
nomes_modos = {1: 'Padrão', 2: 'Escudos', 3: 'Propulsores', 4: 'Torretas'}

#muda modo de energia
def setmodo(modo):
    if modo not in MODOS: return False
    escudo, vel, frontal, torpedo, reducao = MODOS[modo]
    setflag('modoativo', modo)
    setflag('escudomax', escudo)
    setflag('escudo', min(f['escudo'], f['escudomax']))
    setflag('velreal', 7+vel)
    setflag('danofront', frontal)
    setflag('danotorp', torpedo)
    setflag('reducao', reducao)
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
    inimigos[f'Inimigo {(n+1)}'] = {
    "tipo": tipo,
    "hp": int(30 + qthp + sin(rand()) * 6.66),
    "escudo": max(0, int(10 + qtesc + sin(rand()) * v)) if tipo != "leve" or rand()%2 else 0,
    "marcado": False,
    "velocidade": 5 if tipo=="medio" else 4 if tipo=="pesado" else 6,
    "posmapa": max(0, min(99, int((rand()%36)+(sin(rand())*20))))
    }

#cria inimigos no inicio
def init_inimigos(first=True):
    if not first: 
        r = int(rand()%5 + 1)
        while r >0.5:
            r += 0.75*sin(rand())
            if (sin(r)*100) %10 in (0, 1, 2, 3): criarinimigo("medio"); r-=(abs(sin(r)))
            elif (sin(r)*100) %10 in (4, 5, 6): criarinimigo("pesado"); r-=(2*(abs(sin(r))))
            elif (sin(r)*100) %10 in (7, 8, 9): criarinimigo("leve"); r-=(0.5*(abs(sin(r))))
    chance = 12
    q = 0
    n = 1
    l, m, p = 0, 0, 0
    o =  (sin(rand()))*4.44
    while q <= abs(o):
        chance = max(chance, 1)
        for i in range(0, chance):
            if rand()%(i+1) in (1,2,3): criarinimigo("medio"); m += 1; q = l + m + p; break #mais chance de spawnar medios
            if rand()%(i+1) != 0 and l <= (m+p)/2: criarinimigo("leve"); l += 1; n += 0.75
            elif rand()%(i+1) in range (1, 6) and p <= (1.5*m)+(0.75*p): criarinimigo("pesado"); p += 1; n+=2
            elif rand()%(i+1) in (1, 2, 3): criarinimigo("medio"); m += 1; n += 1
        q = l + m + p
        chance -= int(n//q + n//2); chance = max(chance, 1)
        #print(chance)
    if len(inimigos) < 3: init_inimigos(first=False)
    if len(inimigos) >9: 
        while len(inimigos) > 9: inimigos.popitem()


map = ['X'] + ['0']*98 + ['D']
init_inimigos()

def avançar_nave(vel):
    setflag('posmapa', min(99, max(0, f['posmapa']+vel))) #limite do destino

def avançar_inimigos():
    for inimigo in inimigos.values():
        distancia = f['posmapa'] - inimigo['posmapa']
        vel = inimigo['velocidade']
        inimigo['posmapa'] += max(-vel, min(vel, distancia)) #persegue a nave sem ultrapassar

#divide em linhas o array de casas do mapa
def mapsplit():
    map[:] = ['0']*99 + ['D'] #reconstrói as marcas a partir das posições reais
    for inimigo in inimigos.values():
        if map[inimigo['posmapa']] != 'D': map[inimigo['posmapa']] = 'I'
    map[f['posmapa']] = 'X'
    map_segs = []
    for z in range(0, 10): map_segs.append(map[(10*z):((10*z)+10)])
    return map_segs

#dano do inimigo
def hitnave(intensidade):
    intensidade = intensidade.lower()
    danos_base = {'leve': 5, 'medio': 8, 'pesado': 12}
    dano = max(0, danos_base[intensidade]-f['reducao']) #efeito do modo de energia
    if f['desvio']: dano = dano - (dano+1)//3
    if f['escudo'] > 0:
        dano = min(f['escudo'], dano)
        setflag('escudo', f['escudo'] - dano)
        return f'Escudo absorveu {dano} de dano'
    dano = min(f['hp'], dano)
    setflag('hp', f['hp'] - dano)
    return f'Casco recebeu {dano} de dano'

#reduz dano recebido
def desviar():
    if not f['gameon']: return False #or f['acoes'] <= 0
    if f['desvio']:
        setflag('mensagem', 'Desvio já ativo nesta rodada.')
        return False
    setflag('desvio', True)
    setflag('mensagem', 'Desvio ativo: dano inimigo reduzido por 1/3 nesta rodada.')
    #consumir_acao()
    return True

def procurar_ponto_fraco(alvo): #or f['acoes'] <= 0
    if not f['gameon'] or alvo not in inimigos: return False
    if inimigos[alvo]['marcado']:
        setflag('mensagem', f'{alvo} já possui ponto fraco identificado.')
        return False
    inimigos[alvo]['marcado'] = True #+4 de dano permanente contra este alvo
    setflag('mensagem', f'{alvo}: ponto fraco identificado (+4 de dano).')
    #consumir_acao()
    return True

#muda a distribuição de energia
def energia(modo_energia): #or f['acoes'] <= 0
    if not f['gameon']: return False
    if modo_energia == f['modoativo']:
        setflag('mensagem', 'Esse modo de energia já está ativo.')
        return False
    if not setmodo(modo_energia): return False
    setflag('mensagem', f"Distribuição de energia: {nomes_modos[modo_energia]}.")
    #consumir_acao()
    return True

#swtich do overclock
def flip():
    if not f['escudomax']:
        return False
    setflag('overclock', not f['overclock'])
    if not f['overclock']:
        setflag('riscoverclock', 0)
        setflag('mensagem_overclock', '')
    return True

#toda rodada, verifica a chance de o gerador fritar
def atualizaroverclock():
    if not f['overclock'] or not f['escudomax']: return False #verifica se o overclock tá ligado
    setflag('riscoverclock', f['riscoverclock'] + 1)
    if rand() % 6 < min(f['riscoverclock'], 6):
        setflag('escudomax_antigo', f['escudomax'])
        setflag('escudomax', 0)
        setflag('overclock', False)
        setflag('riscoverclock', 0)
        return True
    if f['riscoverclock'] == 1: setflag('mensagem_overclock', "Manter o overclock ligado por muito tempo pode fritar seu gerador!")
    if f['riscoverclock'] in (2, 3): setflag('mensagem_overclock', "Gerador superaquecendo!")
    atributo = cor('vermelho') | (curses.A_BOLD)
    if f['riscoverclock'] > 3: setflag('mensagem_overclock', 'O gerador está praticamente incadencente! Ele vai estourar!')
    return False

def consertar(avaria):
    if not f['mensagem_conserto']:
        setflag('mensagem', f"Consertando {avaria}")
        setflag('mensagem_conserto', True)
    if avaria == "overclock":
        setflag('escudomax', f['escudomax_antigo'])
        setflag('status_overclock', 0)
        setflag('mensagem_overclock', '')
        setflag('riscoverclock', 0)
        timer(100)
        setflag('mensagem_conserto', False)
    setflag('mensagem', '')

#inventario
inv = {}
val = []
def valor():
    val.clear()
    for items in inv:
        val.append(inv[items])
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
pag_2 = f'Um portal de transporte está disponível a 100 klicks de distancia. Alcance-o e você estará a salvo.'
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
    submenu: List["opt"]   = field(default_factory=list)
    action:  Optional[Callable] = None   # (stdscr) → EXIT | BACK | None
    depth:   int = 0



#f"Ações restantes: {f['acoes']}"
def status_nave():
    escudo, vel, frontal, torpedo, reducao = MODOS[1]
    tiro_e, tiro_c = (max(1, dano+f['danofront']) for dano in danos['normal'])
    torp_e, torp_c = (max(1, dano+f['danotorp']) for dano in danos['torpedo'])
    valor_carga = valor()
    return ["STATUS DA NAVE",
        f"Casco: {f['hp']}/80",
        (f"Escudo: {f['escudo']}/{f['escudomax']}", 0, f['escudomax']-escudo*2),
        f"Overclock: {'Ligado' if f['overclock'] else 'Desligado'}",
        f"Rodada: {f['ciclos']}",
        (f"Desvio: {'Ativo' if f['desvio'] else 'Inativo'}", 'verde' if f['desvio'] else 0),
        (f"Energia: {nomes_modos[f['modoativo']]}", 'ciano'),
        (f"Velocidade: {f['velreal']}", 0, f['velreal']-(7+vel)),
        #(f"Tiro escudo: {tiro_e}", 0, tiro_e-max(1, danos['normal'][0]+frontal)),
        (f"Dano AAE: {tiro_c}", 0, tiro_c-max(1, danos['normal'][1]+frontal)),
        (f"Dano Torpedo: {torp_e}", 0, torp_e-max(1, danos['torpedo'][0]+torpedo)),
        #(f"Torp. escudo: {torp_c}", 0, torp_c-max(1, danos['torpedo'][1]+torpedo)),
        (f"Redução dano: {f['reducao']}", 0, f['reducao']-reducao),
        f"Distância: {99-f['posmapa']}",
        f"Valor de Carga: {valor_carga}"]

def mostrar_status(stdscr, items, mostrar_delta=False):
    items = [(item, 0, 0) if not isinstance(item, tuple) else (*item, 0) if len(item) == 2 else item for item in items] #texto, cor, delta opcional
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
    for i, text in enumerate(linhas): 
        atributo = cor("amarelo")|curses.A_BOLD if text.endswith(" *") else curses.A_BOLD if text.startswith("Inimigo") else 0
        stdscr.addstr(2+i, w, "│ " + text.ljust(largura-2) + " │", atributo)
    stdscr.addstr(2+len(linhas), w, "└" + "─"*largura + "┘")


menu_inputs = [f"SETAS: Mover | ENTER: Selecionar | ESC: Voltar | DEL/F12: Sair | M: Mapa | I: Invetário | O: Overclock"]
def mostrar_inputs(stdscr, items):
    y, x = stdscr.getmaxyx()
    stdscr.addstr(y-5, 1, items[0][:x-2])
    stdscr.addstr(y-7, 1, f['mensagem'][:x-2], cor('ciano'))
    stdscr.addstr(y-6, 1, f['mensagem_inimigos'][:x-2], cor('amarelo'))
    stdscr.addstr(y-8, 1, f['mensagem_reforços'], cor_reforços())
    stdscr.addstr(y-9, 1, f['mensagem_overclock'], cor_overclock())
    stdscr.addstr(y-4, 1, barra_timer(), cor_timer())
    
#tempo de rodada, dá pra substituir o caracter depois
def barra_timer():
    global time_elapsed
    blocks = 64 - (time_elapsed - f['last_time'])//4
    setflag('blocks', blocks)
    return "*"*blocks

def cor_timer():
    if f['blocks'] > 40: return cor('ciano')
    elif f['blocks'] > 32: return cor('verde')
    elif f['blocks'] > 16: return cor('amarelo')
    else: return cor('vermelho')

def cor_overclock():
    atributo = cor("vermelho") | (curses.A_BOLD)
    if f['status_overclock'] == -1: return atributo
    if not f['overclock']: return 0
    if f['riscoverclock'] in (1, 2): return cor('amarelo')
    if f['riscoverclock'] in (3, 4): return cor('vermelho')
    if f['riscoverclock'] > 4: return atributo
    return 1

def mostrar_mapa(stdscr, items): #mostra a representação da posição dos players
    h, w = stdscr.getmaxyx()
    posicoes = Counter(i["posmapa"] for i in inimigos.values())
    linha_atual = f['posmapa']//10
    linhas = range(10) if f['mapaexpandido'] else (linha_atual,)
    x = (w-22*3)#//2
    stdscr.addstr(1, x, f'MAPA {linha_atual+1}/10 (M)')
    for y, line in enumerate(linhas, 2):
        if line != 10: stdscr.addstr(y, x, f'|{line+1} |')
        elif line == 10: stdscr.addstr(y, x, f'|{line+1}|')
        for i, text in enumerate(items[line]):
            pos = line*10+i
            atributo = cor(text) | (curses.A_BOLD if posicoes[pos] > 1 else 0)
            if text in ('X','D') and posicoes[pos]: atributo |= curses.A_UNDERLINE #inimigo na mesma casa
            stdscr.addstr(y, 1+ x+3+2*i, str(text + " |"), atributo)


def cor(text):
    cores = {"P": 1, "I": 2,"X": 3,"D": 4,"VERMELHO": 2,"VERDE": 4,"AMARELO": 5,"CIANO": 6}
    return curses.color_pair(text if isinstance(text, int) else cores.get(str(text).upper(), 0))

def cor_reforços():
    if f['temporeforços'] == 1: return cor('vermelho')
    if f['temporeforços'] < 3: return cor('amarelo')
    if f['temporeforços'] >=3: return cor('verde')

def mostrar_inventario(stdscr, items):
    h, w = stdscr.getmaxyx()
    l, largura = 10, 10
    if not f['inv_vis']: return
    if f['inv_vis']:
        for i, items in enumerate(inv):
            g = 1 if i <9 else 0 
            pad = " "*g
            valor_inv = f"Valor: {inv[items]} créditos"
            stdscr.addstr(i+1, w//5, "| " + f"{items}{pad}| {valor_inv}".rjust(len(valor_inv)) + " |")
            largura = max(len("| " + f"{items}{pad}| {valor_inv.rjust(len(valor_inv))}" + "|"), l)
            l = largura
        stdscr.addstr(0, w//5, "┌" + "─"*(largura-1) + "┐")
        stdscr.addstr(1+ len(inv), w//5, "└" + "─" * (largura-1) + "┘")


def draw_extras(stdscr, mostrar_delta=False): #desenha periféricos não interagíveis
    mostrar_status(stdscr, status_nave(), mostrar_delta)
    mostrar_inimigos(stdscr, inimigos)
    mostrar_inputs(stdscr, menu_inputs)
    mostrar_mapa(stdscr, mapsplit())
    mostrar_inventario(stdscr, inv)

def draw_extras_energia(stdscr):
    draw_extras(stdscr, True) #draw_extras com deltas de valor

def draw_menu_horizontal(stdscr, items, selected, draw_extras=None):
    global time_elapsed
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    if draw_extras: draw_extras(stdscr)
    gap = 2
    espaçamento = 1
    button_widths = [len(item.label) + (espaçamento * 2) for item in items]
    x = 1
    y = h - 4
    for idx, item in enumerate(items):
        bw   = button_widths[idx]
        text = item.label.center(bw - 2)
        stdscr.addstr(y + 1, x, "┌" + "─" * (bw - 2) + "┐")
        if idx == selected: stdscr.attron(curses.color_pair(1))
        stdscr.addstr(y + 2, x, "│" + text + "│")
        if idx == selected: stdscr.attroff(curses.color_pair(1))
        stdscr.addstr(y + 3, x, "└" + "─" * (bw - 2) + "┘")
        x += bw + gap

def draw_menu_vertical(stdscr, items, selected, draw_extras=None):
    stdscr.erase()
    h, w = stdscr.getmaxyx()
    if draw_extras: draw_extras(stdscr)
    for idx, item in enumerate(items):
        label = ("▶ " if item.submenu else "  ") + item.label
        x = w // 2 - len(label) // 2
        y = max(12, min(h // 2 - len(items) // 2, h-7-len(items))) + idx #abaixo do mapa
        if idx == selected:
            stdscr.attron(curses.color_pair(1))
            stdscr.addstr(y, x, label)
            stdscr.attroff(curses.color_pair(1))
        else:
            stdscr.addstr(y, x, label)
    stdscr.refresh()

def run_menu(stdscr, items, layout="vertical", draw_extras=draw_extras_energia): #roda em loop constantemente, atualiza o display
    current = 0
    if layout == "horizontal":
        draw, anterior, proximo = draw_menu_horizontal, curses.KEY_LEFT, curses.KEY_RIGHT
    else:
        draw, anterior, proximo = draw_menu_vertical, curses.KEY_UP, curses.KEY_DOWN
    while f['gameon']:
        h,w = stdscr.getmaxyx()
        if h < 24 or w < 80: #evita escrever fora do terminal
            stdscr.erase()
            stdscr.addstr(0, 0, 'Terminal mínimo: 80x24'[:max(0,w-1)])
            stdscr.refresh()
            if stdscr.getch() in (curses.KEY_DC, curses.KEY_F12): return escape_seq()
            continue
        draw(stdscr, items, current, draw_extras)
        key = stdscr.getch()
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
        elif key == 27 and layout == "vertical": return BACK
        elif key == curses.KEY_F12 or key == curses.KEY_DC: return escape_seq()
        elif key in (ord("o"), ord("O")): flip()
        elif key in (ord("c"), ord("C")): consertar('overclock') #placeholder até implementar função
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
            lista.append(opt(nome, action=lambda s, tipo=opçao, alvo=nome: atirar(stdscr, tipo, alvo)))
    lista.append(opt("Voltar", action=lambda s: BACK))
    return lista


danos = {'normal': (8,16), 'torpedo': (24,5)} #escudo, casco
def atirar(stdscr, tipo, alvo): #or f['acoes'] <= 0
    if not f['gameon'] or alvo not in inimigos: return False
    inimigo = inimigos[alvo]
    if tipo not in danos: return False
    #timer
    tempo = 255
    t = tempo - f['ciclos']//3
    setflag('mensagem', "Mirando...")
    lambda s: draw_extras(stdscr)
    timer(t//12)
    #--
    escudo = inimigo['escudo'] > 0
    bonus = f['danofront'] if tipo == 'normal' else f['danotorp']
    dano = max(1, danos[tipo][0 if escudo else 1] + bonus + 4*inimigo['marcado']) #mínimo de 1
    parte = 'escudo' if escudo else 'hp'
    dano = min(dano, inimigo[parte])
    inimigo[parte] -= dano #o escudo absorve o tiro inteiro
    msg = f"{alvo}: {dano} de dano no {'escudo' if escudo else 'casco'}."
    if inimigo['hp'] == 0:
        inimigos.pop(alvo)
        msg += ' Destruído!'
    setflag('mensagem', msg)
    #consumir_acao()
    return True

#menu tree
#strings que determinam o menu de interagíveis
MENU = [opt("Desviar", action=lambda s: desviar()),
    opt("Atirar", submenu=lambda s, opçao='normal': listar_inimigos(s, opçao)),
    opt("Torpedo", submenu=lambda: listar_inimigos('torpedo')),
    opt("Ponto Fraco", submenu=lambda: listar_inimigos('ponto_fraco')),
    opt("Abrir Painel de Utilitários", submenu=[
        opt("Distribuição Padrão", action=lambda s: energia(1)),
        opt("Divergir Para Escudos", action=lambda s: energia(2)),
        opt("Divergir Para Propulsores", action=lambda s: energia(3)),
        opt("Divergir Para Torretas", action=lambda s: energia(4)),
        opt("Voltar", action=lambda s: BACK)])]
    #opt("Consertar", action=lambda s: pass)
#roda toda rodada, determina chance de novos inimigos spawnarem
def reforços():
        np = 1
        if 'pesado' not in [inimigos[inimigo]['tipo'] for inimigo in inimigos]: np = 2
        nm = [inimigos[inimigo]['tipo'] for inimigo in inimigos]
        if len(nm) < 4: np += 1.5
        ciclos = f['ciclos']
        ra = (np+16)* f['ciclos']//len(inimigos)
        odd_reforços = max(255 - ciclos - ra, 1)
        if f['temporeforços']: return f['reforços']
        setflag('reforços', 0)
        rb = 0
        for tentativas in range(1, ciclos):
            rc = rand()%max(odd_reforços - rb//3, 1)
            qtd = np*(2 + tentativas)
            if rc > rb + ra//16: 
                continue
            setflag('reforços', min(f['reforços'] + 1, 9))
            setflag('temporeforços', max((rand()%qtd) - f['ciclos']%f['reforços'] - ra - rb, 1))
            rb += (1*np)
        setflag('mensagem_reforços', f'{f['reforços']} reforços chegando em {f['temporeforços']} rodadas!')
        while f['reforços'] + len(inimigos) >= 20:
            if f['reforços'] >1: setflag('reforços', f['reforços'] -1)
            elif f['reforços'] ==0: setflag('reforços', 0)
        return f['reforços']

for inimigo in inimigos.values():
    print(inimigo['tipo'])
#exit()

def eor(): #processa end of round, toda a lógica que deve ser aplicada ao final de ciclo
    if atualizaroverclock(): 
        setflag('mensagem_overclock', 'Overclock fritou o gerador de escudos')
        setflag('status_overclock', -1)
    hp, escudo = f['hp'], f['escudo']
    for inimigo in inimigos.values():
        hitnave(inimigo['tipo'])
        if f['hp'] == 0:
            setflag('gameon', False)
            break
    msg = f"R{f['ciclos']}: inimigos causaram {hp-f['hp']} no casco e {escudo-f['escudo']} no escudo."
    if f['hp'] > 0:
        setflag('escudo', f['escudomax']) 
        msg += ' Escudo regenerado.'
        avançar_nave(f['velreal'])
        avançar_inimigos()
        if f['posmapa'] == 99:
            setflag('gamewin', True)
            setflag('gameon', False)
        else:
            setflag('ciclos', f['ciclos']+1)
            #setflag('acoes', 3)
    setflag('desvio', False)
    setflag('mensagem_inimigos', msg)

    #reforços
    
    if len(inimigos) < 18: reforços()

    def tipo_reforço():
        t = max(f['ciclos']//50, 5)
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

def increment(stdscr): #thread que roda paralelamente constantemente, determina o timer dos ciclos
    global time_elapsed
    tciclo = 255
    last_time = 0
    #y,x = stdscr.getmaxyx()
    def cycledecay():
        n = f['ciclos']//100
        if f['ciclos']%4+n == 0: f['decay'] = f['decay'] + n
        return f['decay']
    while f['gameon']:
        time_elapsed += 1
        timer(1)
        #if f['gamewin']: break
        #stdscr.addstr(h-15, w//2, str(time_elapsed))
        #stdscr.refresh()
        if not f['gamestart'] and time_elapsed - last_time >= max(tciclo - cycledecay(), 10):
            eor()
            last_time = time_elapsed
            setflag('last_time', last_time)
#setflag('hp', 999999)

#entry point
def main(stdscr): #ponto de entrada do curses, que desenha o display
    thread = Thread(target=increment, args=[stdscr], daemon=True)
    thread.start()
    curses.curs_set(0)
    curses.noecho()
    stdscr.keypad(True)
    curses.typeahead(-1)
    #curses.set_escdelay(25)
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
    global pagina
    while f['gamestart']:
        stdscr.erase()
        h,w = stdscr.getmaxyx()
        msg = intro[pagina]
        stdscr.addstr(h//2, max(0,(w-len(intro[pagina]))//2), msg.center(len(max(intro))//2))
        stdscr.refresh()
        stdscr.getch()
        pagina += 1
        if pagina > 3: setflag('gamestart', False)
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
        if h >= 24 and w >= 80: draw_extras_energia(stdscr)
        win = f'Você conseguiu alcançar o portal! {valor()} créditos sobreviveram à viagem.'
        cabum = f'Você derrotou todos os piratas! {valor()} créditos sobreviveram à viagem.'
        msg = (win if inimigos else cabum) if f['gamewin'] else 'DERROTA! Sua nave foi destruída.'
        stdscr.addstr(h//2, max(0,(w-len(msg))//2), msg[:max(0,w-1)])
        stdscr.addstr(h-2, 1, 'Pressione qualquer tecla para sair.'[:max(0,w-2)])
        stdscr.refresh()
        stdscr.getch()





time_elapsed = 0
if __name__ == '__main__':
    curses.wrapper(main)
    print(time_elapsed%60)
    timer(1)