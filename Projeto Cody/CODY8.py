import math  # usada para recusar valores como infinito ou NaN
import json  # biblioteca padrão: guarda listas e dicionários em arquivo e lê de volta
import os    # usada para ver se o arquivo já existe e para criar pastas
from datetime import date, datetime  # date = data de hoje; datetime = converte texto em data

# reportlab NÃO vem com o Python: precisa instalar com  pip install reportlab
# O try/except evita que o programa inteiro quebre se ela não estiver instalada
try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.pdfgen import canvas
    REPORTLAB_OK = True
except ImportError:
    REPORTLAB_OK = False

# Nome do arquivo onde os dados ficam guardados (maiúsculas = valor fixo, que não muda)
ARQUIVO = "dados.json"
# Textos de status dos pedidos (valores fixos, por isso em maiúsculas).
# Usar sempre estas constantes evita erro de digitação nas comparações
STATUS_NA_FILA = "na fila"
STATUS_CONCLUÍDO = "concluído"
STATUS_CANCELADO = "cancelado"

# Abaixo desta fração do peso inicial o rolo é avisado como "estoque baixo"
LIMITE_ESTOQUE_BAIXO = 0.10   # 10%

# Pasta onde os PDFs gerados serão guardados
PASTA_PDF = "pdfs"

# Cores e medidas do design dos PDFs (código hexadecimal, o mesmo usado em sites)
COR_PRINCIPAL = "#1F3A5F"   # azul escuro
COR_DESTAQUE = "#E07B00"    # laranja
COR_FUNDO = "#F3F4F6"       # cinza bem claro
COR_BORDA = "#D1D5DB"
COR_TEXTO = "#222222"
COR_SUAVE = "#6B7280"       # cinza para textos secundários
COR_PERIGO = "#C0392B"      # vermelho (gastos)
COR_SUCESSO = "#2E8B57"     # verde (lucro)
MARGEM = 40                 # espaço nas laterais da folha

# Posição horizontal de cada coluna da tabela do relatório
COL_ID, COL_PECA, COL_SOLIC = 50, 80, 235
COL_GRAMAS, COL_CUSTO, COL_PRECO = 400, 475, 545     # estas três são alinhadas pela direita

# Salvar e carregar
def carregar_dados():
    # Na primeira vez que o programa roda, o arquivo ainda não existe:
    # nesse caso devolve tudo vazio
    if not os.path.exists(ARQUIVO):
        return [], {}, []

    # "r" = ler; encoding="utf-8" garante que acentos e ç sejam lidos certo
    with open(ARQUIVO, "r", encoding="utf-8") as arquivo:
        dados = json.load(arquivo)   # transforma o texto do arquivo de volta em dicionário

    # .get(chave, padrão) devolve o padrão se a chave não existir no arquivo
    rolos = dados.get("rolos", [])
    configurações = dados.get("configurações", {})
    pedidos = dados.get("pedidos", [])
    return rolos, configurações, pedidos

def salvar_dados(rolos, configurações, pedidos):
    # Junta as três coisas em um único dicionário, que vira o conteúdo do arquivo
    dados = {
        "rolos": rolos,
        "configurações": configurações,
        "pedidos": pedidos,
    }

    # "w" = escrever (apaga o conteúdo antigo e grava tudo de novo)
    with open(ARQUIVO, "w", encoding="utf-8") as arquivo:
        # ensure_ascii=False mantém os acentos legíveis no arquivo
        # indent=4 deixa o arquivo organizado para quem abrir e ler
        json.dump(dados, arquivo, ensure_ascii=False, indent=4)

# Dados e funções dos rolos
def cadastrar_rolo(rolos):
    # Pede ao usuário os dados do rolo. Cada pergunta repete até a resposta ser válida.
    # .upper() deixa o material em maiúsculas
    material = pedir_texto("Material (PLA, PETG...)").upper()
    cor = pedir_texto("Cor")
    preço = perguntar_número("Preço pago (R$)")
    peso = perguntar_número("Peso inicial (g)")

    # Monta o dicionário do rolo, com um campo nomeado para cada informação
    rolo = {
        "id": len(rolos) + 1,       # número do rolo (1, 2, 3...)
        "material": material,
        "cor": cor,
        "preço": preço,
        "peso_inicial": peso,       # usado depois para calcular o preço por grama
        "gramas_restantes": peso,   # começa cheio e vai diminuindo a cada impressão
    }

    # Adiciona o rolo ao final da lista
    rolos.append(rolo)
    print(f"Rolo {rolo['id']} cadastrado!")

def rolo_com_pouco(rolo):
    # True se o que sobrou é igual ou menor que 10% do peso inicial
    return rolo["gramas_restantes"] <= rolo["peso_inicial"] * LIMITE_ESTOQUE_BAIXO


def listar_estoque(rolos):
    # Se a lista estiver vazia, avisa e sai da função
    if not rolos:
        print("Nenhum rolo cadastrado.")
        return

    # Percorre a lista e mostra uma linha por rolo
    for r in rolos:
        aviso = "  <-- ESTOQUE BAIXO" if rolo_com_pouco(r) else ""
        print(f"[{r['id']}] {r['material']} {r['cor']} - "
              f"{r['gramas_restantes']:.0f} g restantes{aviso}")

# Orçamento
def pedir_texto(texto):
    # Pergunta um texto e repete até o usuário digitar alguma coisa (não aceita vazio)
    while True:
        resposta = input(f"{texto}: ").strip()
        if resposta != "":
            return resposta
        print("Este campo não pode ficar vazio.")


def converter_inteiro(texto):
    # Devolve o número inteiro do texto, ou None se o texto não for um inteiro válido.
    # try/except: tenta converter e, se o Python reclamar (ValueError), não quebra o programa.
    try:
        return int(texto)
    except ValueError:
        return None


def perguntar_inteiro(texto):
    # Pergunta um número inteiro maior que zero (ex.: o id de um rolo) até receber um válido
    while True:
        número = converter_inteiro(input(f"{texto}: ").strip())
        if número is not None and número > 0:
            return número
        print("Digite um número inteiro maior que zero.")


def perguntar_número(texto, atual=None, aceita_zero=False):
    # Pergunta um número decimal e REPETE até o usuário digitar um valor válido.
    # Se já existe um valor atual, mostra entre colchetes e, se o usuário
    # só apertar Enter, mantém esse valor.
    # aceita_zero=False: o valor precisa ser maior que zero; True: pode ser 0.
    while True:
        if atual is None:
            resposta = input(f"{texto}: ").strip()
        else:
            resposta = input(f"{texto} [atual: {atual}]: ").strip()
            if resposta == "":
                return atual

        # Troca vírgula por ponto, porque no Brasil se digita 0,85 e o float() só entende 0.85
        try:
            número = float(resposta.replace(",", "."))
        except ValueError:
            print("Valor inválido. Digite um número, por exemplo 12,5.")
            continue

        # math.isfinite recusa "inf" e "nan", que o float() aceitaria
        if not math.isfinite(número):
            print("Valor inválido. Digite um número, por exemplo 12,5.")
            continue
        if número < 0 or (número == 0 and not aceita_zero):
            if aceita_zero:
                print("O valor não pode ser negativo.")
            else:
                print("O valor precisa ser maior que zero.")
            continue
        return número

def pedir_configurações(configurações):
    # .get() devolve None se a chave ainda não existe (primeira vez),
    # e devolve o valor guardado se já existe.
    # A função altera o dicionário que recebeu, sem precisar de return.
    # Potência precisa ser maior que zero; kWh e margem podem ser 0.
    configurações["potência_w"] = perguntar_número(
        "Potência da impressora (W)", configurações.get("potência_w"))
    configurações["preço_kwh"] = perguntar_número(
        "Preço do kWh (R$)", configurações.get("preço_kwh"), aceita_zero=True)
    configurações["margem_percentual"] = perguntar_número(
        "Margem de lucro (%)", configurações.get("margem_percentual"), aceita_zero=True)

def calcular_custo_filamento(rolo, gramas):
    # Primeiro acha quanto custa 1 grama deste rolo, depois multiplica pelas gramas da peça
    preço_por_grama = rolo["preço"] / rolo["peso_inicial"]
    return preço_por_grama * gramas

def calcular_custo_energia(horas, potência_w, preço_kwh):
    # Converte watts para quilowatts (o preço da conta de luz é por kWh)
    potência_kw = potência_w / 1000
    return potência_kw * horas * preço_kwh

def calcular_preço_final(filamento, energia, margem_percentual):
    # Converte a porcentagem digitada (20) para fração (0.20) e aplica sobre o custo total
    margem = margem_percentual / 100
    return (filamento + energia) * (1 + margem)

# Pedidos
def buscar_rolo(rolos, id_rolo):
    # Percorre a lista procurando o rolo que tem o id informado
    for rolo in rolos:
        if rolo["id"] == id_rolo:
            return rolo   # achou: devolve o rolo e encerra a função
    return None           # percorreu tudo e não achou


def criar_pedido(rolos, pedidos, configurações):
    # Sem rolos cadastrados não dá para fazer um pedido
    if not rolos:
        print("Cadastre um rolo antes de criar um pedido.")
        return

    # Dados da peça (perguntar_número já aceita vírgula decimal)
    solicitante = pedir_texto("Nome do solicitante")
    peça = pedir_texto("Nome da peça")
    gramas = perguntar_número("Gramas da peça")
    horas = perguntar_número("Horas de impressão")

    # Mostra o estoque e pede o id do rolo
    print("\nRolos disponíveis:")
    listar_estoque(rolos)
    id_rolo = perguntar_inteiro("Id do rolo")
    rolo = buscar_rolo(rolos, id_rolo)

    # Confere o rolo antes de seguir; se algo estiver errado, sai da função
    if rolo is None:
        print("Rolo não encontrado.")
        return
    if gramas > rolo["gramas_restantes"]:
        print(f"Este rolo só tem {rolo['gramas_restantes']:.0f} g restantes.")
        return

    # Mostra os valores atuais; Enter mantém, digitar outro atualiza
    print("\nConfirme os valores do orçamento:")
    pedir_configurações(configurações)

    # Calcula o orçamento com as três funções
    custo_filamento = calcular_custo_filamento(rolo, gramas)
    custo_energia = calcular_custo_energia(
        horas, configurações["potência_w"], configurações["preço_kwh"])
    preço = calcular_preço_final(
        custo_filamento, custo_energia, configurações["margem_percentual"])

    # Mostra o detalhamento
    print("\n--- Orçamento ---")
    print(f"Filamento: R$ {custo_filamento:.2f}")
    print(f"Energia:   R$ {custo_energia:.2f}")
    print(f"Total:     R$ {preço:.2f}")

    # Só cria o pedido se o usuário confirmar
    confirma = input("\nConfirmar pedido? (s/n): ").strip().lower()
    if confirma != "s":
        print("Pedido não criado.")
        return

    # Monta o dicionário do pedido, como fizemos com o rolo
    pedido = {
        "id": len(pedidos) + 1,
        "data": date.today().isoformat(),   # NOVO: data de hoje no formato 2026-12-01
        "solicitante": solicitante,
        "peça": peça,
        "gramas": gramas,
        "horas": horas,
        "rolo_id": rolo["id"],   # guarda só o id do rolo, e não o rolo inteiro
        "custo_filamento": custo_filamento,   # NOVO: guardados para o relatório do dia
        "custo_energia": custo_energia,       # NOVO
        "preço": preço,          # valor calculado na hora, não muda se o kWh mudar depois
        "status": STATUS_NA_FILA,
    }
    pedidos.append(pedido)
    # Desconta as gramas do pedido do rolo, para o próximo pedido já enxergar o que sobrou
    rolo["gramas_restantes"] = rolo["gramas_restantes"] - gramas

    print(f"Pedido {pedido['id']} criado!")
    print(f"Sobraram {rolo['gramas_restantes']:.0f} g no rolo {rolo['id']}.")
    if rolo_com_pouco(rolo):
        print(f"ATENÇÃO: o rolo {rolo['id']} está com pouco filamento!")

    # NOVO: oferece o PDF do orçamento logo depois de criar o pedido
    gerar = input("\nGerar PDF do orçamento agora? (s/n): ").strip().lower()
    if gerar == "s" and pdf_disponivel():
        caminho = gerar_pdf_orcamento(pedido, rolo)
        print(f"PDF salvo em: {caminho}")


def filtrar_na_fila(pedidos):
    # Devolve só os pedidos que ainda estão esperando para imprimir
    na_fila = []
    for p in pedidos:
        if p["status"] == STATUS_NA_FILA:
            na_fila.append(p)
    return na_fila


def listar_fila(pedidos):
    # Pega só os pedidos pendentes (os concluídos continuam guardados, mas não aparecem aqui)
    na_fila = filtrar_na_fila(pedidos)

    # Se não sobrou nenhum, avisa e sai da função
    if not na_fila:
        print("Nenhum pedido na fila.")
        return

    # Uma linha por pedido (sem o status, porque todos aqui estão na fila)
    for p in na_fila:
        print(f"[{p['id']}] {p['solicitante']} - {p['peça']} - "
              f"{p['gramas']:.0f} g (rolo {p['rolo_id']}) - "
              f"R$ {p['preço']:.2f}")

def buscar_pedido(pedidos, id_pedido):
    # Mesma ideia do buscar_rolo: percorre a lista procurando o id
    for pedido in pedidos:
        if pedido["id"] == id_pedido:
            return pedido
    return None


def concluir_impressao(pedidos):
    # Usa o mesmo filtro da fila para pegar só os pedidos pendentes
    na_fila = filtrar_na_fila(pedidos)

    # Se não sobrou nenhum, não há o que concluir
    if not na_fila:
        print("Nenhum pedido na fila para concluir.")
        return False

    print("\nPedidos na fila:")
    listar_fila(na_fila)

    texto = input("\nId do pedido concluído (Enter para voltar): ").strip()
    if texto == "":
        print("Nada foi alterado.")
        return False
    id_pedido = converter_inteiro(texto)
    if id_pedido is None:
        print("Digite apenas números!")
        return False

    # Procura só entre os pedidos da fila
    pedido = buscar_pedido(na_fila, id_pedido)
    if pedido is None:
        print("Esse pedido não está na fila.")
        return False

    pedido["status"] = STATUS_CONCLUÍDO
    pedido["data_conclusao"] = date.today().isoformat()   # NOVO: quando foi concluído
    print(f"Pedido {pedido['id']} ({pedido['peça']}) concluído!")
    return True

def cancelar_pedido(rolos, pedidos):
    # Só os pedidos que ainda estão na fila podem ser cancelados
    na_fila = filtrar_na_fila(pedidos)

    # Se não sobrou nenhum, não há o que cancelar
    if not na_fila:
        print("Nenhum pedido na fila para cancelar.")
        return False

    print("\nPedidos na fila:")
    listar_fila(na_fila)

    texto = input("\nId do pedido a cancelar (Enter para voltar): ").strip()
    if texto == "":
        print("Nada foi alterado.")
        return False
    id_pedido = converter_inteiro(texto)
    if id_pedido is None:
        print("Digite apenas números!")
        return False

    # Procura só entre os pedidos da fila
    pedido = buscar_pedido(na_fila, id_pedido)
    if pedido is None:
        print("Esse pedido não está na fila.")
        return False

    # Acha o rolo do pedido, porque é dele que as gramas voltam
    rolo = buscar_rolo(rolos, pedido["rolo_id"])
    if rolo is None:
        print("Rolo do pedido não encontrado. Pedido não cancelado.")
        return False

    # Pede confirmação, porque a ação mexe no estoque
    confirma = input(f"Cancelar o pedido {pedido['id']} "
                     f"({pedido['peça']}, {pedido['gramas']:.0f} g)? (s/n): ").strip().lower()
    if confirma != "s":
        print("Nada foi alterado.")
        return False

    # Devolve as gramas ao rolo e marca o pedido como cancelado
    rolo["gramas_restantes"] = rolo["gramas_restantes"] + pedido["gramas"]
    pedido["status"] = STATUS_CANCELADO
    pedido["data_cancelamento"] = date.today().isoformat()   # NOVO: quando foi cancelado

    print(f"Pedido {pedido['id']} cancelado!")
    print(f"O rolo {rolo['id']} voltou a ter {rolo['gramas_restantes']:.0f} g.")
    return True

# ===================== NOVO: PDFs =====================

def pdf_disponivel():
    # Confere se a biblioteca reportlab foi instalada
    if not REPORTLAB_OK:
        print("Para gerar PDF é preciso instalar a biblioteca: pip install reportlab")
        return False
    return True


def formatar_real(valor):
    # 1234.5 -> "R$ 1.234,50" (padrão brasileiro: ponto nos milhares, vírgula nos centavos)
    texto = f"{valor:,.2f}"                                   # 1,234.50
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


def formatar_data(data_iso):
    # "2026-12-01" -> "01/12/2026"
    ano, mes, dia = data_iso.split("-")   # split("-") quebra o texto em 3 pedaços
    return f"{dia}/{mes}/{ano}"


# ---------- Design dos PDFs ----------
# Medidas do reportlab são em "pontos": a folha A4 tem 595 de largura e 842 de altura.
# A posição (0, 0) fica no CANTO INFERIOR ESQUERDO; y cresce para cima.

def hexcor(codigo):
    # Converte um código como "#1F3A5F" em uma cor que o reportlab entende
    return colors.HexColor(codigo)


def desenhar_cabecalho(c, titulo, linha_1, linha_2):
    # Faixa azul no topo com a marca CODY à esquerda e o título do documento à direita
    largura, altura = A4
    c.setFillColor(hexcor(COR_PRINCIPAL))
    c.rect(0, altura - 100, largura, 100, fill=1, stroke=0)    # fill=1: pinta; stroke=0: sem borda
    c.setFillColor(hexcor(COR_DESTAQUE))
    c.rect(0, altura - 106, largura, 6, fill=1, stroke=0)      # filete laranja embaixo da faixa

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 30)
    c.drawString(MARGEM, altura - 55, "CODY")
    c.setFont("Helvetica", 10)
    c.drawString(MARGEM, altura - 75, "Laboratório de Impressão 3D")

    c.setFont("Helvetica-Bold", 16)
    c.drawRightString(largura - MARGEM, altura - 45, titulo)
    c.setFont("Helvetica", 10)
    c.drawRightString(largura - MARGEM, altura - 62, linha_1)
    c.drawRightString(largura - MARGEM, altura - 76, linha_2)


def desenhar_cabecalho_curto(c, texto):
    # Faixa fina usada nas páginas seguintes do relatório
    largura, altura = A4
    c.setFillColor(hexcor(COR_PRINCIPAL))
    c.rect(0, altura - 40, largura, 40, fill=1, stroke=0)
    c.setFillColor(hexcor(COR_DESTAQUE))
    c.rect(0, altura - 44, largura, 4, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(MARGEM, altura - 26, "CODY")
    c.setFont("Helvetica", 9)
    c.drawRightString(largura - MARGEM, altura - 25, texto)


def desenhar_rodape(c, texto):
    # Linha fina, texto à esquerda e número da página à direita
    largura, altura = A4
    c.setStrokeColor(hexcor(COR_BORDA))
    c.setLineWidth(0.8)
    c.line(MARGEM, 45, largura - MARGEM, 45)
    c.setFillColor(hexcor(COR_SUAVE))
    c.setFont("Helvetica", 8)
    c.drawString(MARGEM, 30, texto)
    c.drawRightString(largura - MARGEM, 30, f"Página {c.getPageNumber()}")


def titulo_secao(c, texto, y):
    # Título pequeno em laranja com um traço embaixo
    c.setFillColor(hexcor(COR_DESTAQUE))
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGEM, y, texto)
    c.setStrokeColor(hexcor(COR_DESTAQUE))
    c.setLineWidth(1.5)
    c.line(MARGEM, y - 5, MARGEM + 28, y - 5)


def campo(c, x, y, nome, valor):
    # Um "campo": nome pequeno e cinza em cima, valor em negrito embaixo
    c.setFillColor(hexcor(COR_SUAVE))
    c.setFont("Helvetica", 7.5)
    c.drawString(x, y, nome)
    c.setFillColor(hexcor(COR_TEXTO))
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x, y - 14, valor)


def gerar_pdf_orcamento(pedido, rolo):
    # Cria a pasta dos PDFs se ainda não existir (exist_ok=True: não dá erro se já existe)
    os.makedirs(PASTA_PDF, exist_ok=True)
    caminho = os.path.join(PASTA_PDF, f"orcamento_pedido_{pedido['id']}.pdf")

    c = canvas.Canvas(caminho, pagesize=A4)   # "folha em branco" do PDF
    largura, altura = A4

    # Se o pedido é antigo e não tem data, mostra um aviso no lugar
    data_texto = formatar_data(pedido["data"]) if "data" in pedido else "não registrada"

    # Se o rolo foi apagado, não quebra o programa
    if rolo is None:
        material = "não encontrado"
    else:
        material = f"{rolo['material']} {rolo['cor']}"

    # {:03d} escreve o número com 3 dígitos: 7 vira 007
    desenhar_cabecalho(c, "ORÇAMENTO", f"Pedido nº {pedido['id']:03d}", f"Data: {data_texto}")

    # ----- Cartão com os dados do pedido -----
    y = altura - 140
    titulo_secao(c, "DADOS DO PEDIDO", y)
    y -= 15
    altura_cartao = 112
    c.setFillColor(hexcor(COR_FUNDO))
    c.setStrokeColor(hexcor(COR_BORDA))
    c.setLineWidth(0.8)
    c.roundRect(MARGEM, y - altura_cartao, largura - 2 * MARGEM, altura_cartao, 8,
                fill=1, stroke=1)                      # retângulo com cantos arredondados

    x_esq = MARGEM + 18          # primeira coluna
    x_dir = largura / 2 + 10     # segunda coluna
    campo(c, x_esq, y - 24, "SOLICITANTE", pedido["solicitante"][:32])
    campo(c, x_esq, y - 56, "PEÇA", pedido["peça"][:32])        # [:32] corta nomes muito longos
    campo(c, x_esq, y - 88, "MATERIAL", material)
    campo(c, x_dir, y - 24, "DATA", data_texto)
    campo(c, x_dir, y - 56, "PESO DA PEÇA", f"{pedido['gramas']:.0f} g")
    campo(c, x_dir, y - 88, "TEMPO DE IMPRESSÃO", f"{pedido['horas']:.1f} h")
    y -= altura_cartao + 35

    # ----- Tabela de valores -----
    titulo_secao(c, "DETALHAMENTO", y)
    y -= 15
    c.setFillColor(hexcor(COR_PRINCIPAL))
    c.rect(MARGEM, y - 24, largura - 2 * MARGEM, 24, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 9)
    c.drawString(MARGEM + 12, y - 16, "ITEM")
    c.drawRightString(largura - MARGEM - 12, y - 16, "VALOR")
    y -= 24

    # Cada item é (nome, detalhe, valor). Pedidos antigos não têm os custos separados.
    if "custo_filamento" in pedido:
        margem = pedido["preço"] - pedido["custo_filamento"] - pedido["custo_energia"]
        itens = [
            ("Filamento", f"{material} - {pedido['gramas']:.0f} g", pedido["custo_filamento"]),
            ("Energia elétrica", f"{pedido['horas']:.1f} h de impressão", pedido["custo_energia"]),
            ("Margem de lucro", "Aplicada sobre o custo total", margem),
        ]
    else:
        itens = [("Impressão 3D", pedido["peça"][:40], pedido["preço"])]

    # enumerate dá o número da volta (i) junto com o item; i % 2 alterna 0, 1, 0, 1...
    for i, (nome, detalhe, valor) in enumerate(itens):
        c.setFillColor(colors.white if i % 2 == 0 else hexcor(COR_FUNDO))
        c.rect(MARGEM, y - 38, largura - 2 * MARGEM, 38, fill=1, stroke=0)
        c.setFillColor(hexcor(COR_TEXTO))
        c.setFont("Helvetica-Bold", 11)
        c.drawString(MARGEM + 12, y - 16, nome)
        c.setFillColor(hexcor(COR_SUAVE))
        c.setFont("Helvetica", 8.5)
        c.drawString(MARGEM + 12, y - 29, detalhe)
        c.setFillColor(hexcor(COR_TEXTO))
        c.setFont("Helvetica-Bold", 11)
        c.drawRightString(largura - MARGEM - 12, y - 22, formatar_real(valor))
        c.setStrokeColor(hexcor(COR_BORDA))
        c.setLineWidth(0.6)
        c.line(MARGEM, y - 38, largura - MARGEM, y - 38)
        y -= 38

    # ----- Caixa do total -----
    y -= 25
    largura_total = 230
    x_total = largura - MARGEM - largura_total
    c.setFillColor(hexcor(COR_DESTAQUE))
    c.roundRect(x_total, y - 52, largura_total, 52, 8, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x_total + 16, y - 31, "TOTAL")
    c.setFont("Helvetica-Bold", 20)
    c.drawRightString(x_total + largura_total - 16, y - 34, formatar_real(pedido["preço"]))

    # Observação à esquerda da caixa do total
    c.setFillColor(hexcor(COR_SUAVE))
    c.setFont("Helvetica", 8)
    c.drawString(MARGEM, y - 24, "Valor calculado com base no custo do filamento,")
    c.drawString(MARGEM, y - 35, "da energia elétrica e da margem de lucro.")

    hoje = formatar_data(date.today().isoformat())
    desenhar_rodape(c, f"Orçamento gerado pelo CODY em {hoje}")

    c.save()   # grava o arquivo PDF
    return caminho


def cabecalho_tabela_dia(c, y):
    # Linha azul com os nomes das colunas; devolve o y logo abaixo dela
    largura, altura = A4
    c.setFillColor(hexcor(COR_PRINCIPAL))
    c.rect(MARGEM, y - 22, largura - 2 * MARGEM, 22, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(COL_ID, y - 15, "ID")
    c.drawString(COL_PECA, y - 15, "PEÇA")
    c.drawString(COL_SOLIC, y - 15, "SOLICITANTE")
    c.drawRightString(COL_GRAMAS, y - 15, "GRAMAS")
    c.drawRightString(COL_CUSTO, y - 15, "CUSTO")
    c.drawRightString(COL_PRECO, y - 15, "PREÇO")
    return y - 22


def linha_resumo(c, x_nome, x_valor, y, nome, valor, negrito=False):
    # Uma linha do resumo: nome à esquerda e valor alinhado à direita
    c.setFillColor(hexcor(COR_TEXTO))
    c.setFont("Helvetica-Bold" if negrito else "Helvetica", 10.5)
    c.drawString(x_nome, y, nome)
    c.drawRightString(x_valor, y, valor)


def gerar_relatorio_dia(pedidos, data_iso):
    # 1) Separa só os pedidos criados na data pedida
    do_dia = []
    for p in pedidos:
        # .get evita erro em pedidos antigos sem data; cancelados não entram nos gastos
        if p.get("data") == data_iso and p["status"] != STATUS_CANCELADO:
            do_dia.append(p)

    if not do_dia:
        return None    # nada para mostrar: quem chamou decide o que avisar

    # 2) Soma os totais do dia
    total_filamento = 0
    total_energia = 0
    total_receita = 0
    total_gramas = 0
    total_horas = 0
    for p in do_dia:
        total_filamento += p.get("custo_filamento", 0)   # += é o mesmo que x = x + ...
        total_energia += p.get("custo_energia", 0)
        total_receita += p["preço"]
        total_gramas += p["gramas"]
        total_horas += p["horas"]
    total_custo = total_filamento + total_energia
    lucro = total_receita - total_custo

    # Quantos pedidos (de qualquer data de criação) foram concluídos ou cancelados neste dia
    concluídos = 0
    cancelados = 0
    for p in pedidos:
        if p.get("data_conclusao") == data_iso:
            concluídos += 1
        if p.get("data_cancelamento") == data_iso:
            cancelados += 1

    # 3) Desenha o PDF
    os.makedirs(PASTA_PDF, exist_ok=True)
    caminho = os.path.join(PASTA_PDF, f"relatorio_{data_iso}.pdf")
    c = canvas.Canvas(caminho, pagesize=A4)
    largura, altura = A4
    data_texto = formatar_data(data_iso)
    rodape_texto = f"Relatório de gastos do dia {data_texto} - gerado pelo CODY"

    desenhar_cabecalho(c, "RELATÓRIO DO DIA", data_texto, f"{len(do_dia)} pedido(s)")

    # ----- Quatro cartões de destaque -----
    y = altura - 140
    cartoes = [
        ("PEDIDOS", str(len(do_dia)), COR_PRINCIPAL),
        ("GASTO TOTAL", formatar_real(total_custo), COR_PERIGO),
        ("RECEITA", formatar_real(total_receita), COR_DESTAQUE),
        ("LUCRO", formatar_real(lucro), COR_SUCESSO),
    ]
    largura_cartao = (largura - 2 * MARGEM - 3 * 10) / 4     # 4 cartões e 3 espaços de 10
    for i, (nome, valor, cor_faixa) in enumerate(cartoes):
        x = MARGEM + i * (largura_cartao + 10)
        c.setFillColor(hexcor(COR_FUNDO))
        c.setStrokeColor(hexcor(COR_BORDA))
        c.setLineWidth(0.8)
        c.rect(x, y - 62, largura_cartao, 62, fill=1, stroke=1)
        c.setFillColor(hexcor(cor_faixa))
        c.rect(x, y - 5, largura_cartao, 5, fill=1, stroke=0)   # faixa colorida no topo
        c.setFillColor(hexcor(COR_SUAVE))
        c.setFont("Helvetica", 7.5)
        c.drawString(x + 10, y - 23, nome)
        c.setFillColor(hexcor(COR_TEXTO))
        c.setFont("Helvetica-Bold", 13)
        c.drawString(x + 10, y - 46, valor)
    y -= 62 + 35

    # ----- Tabela dos pedidos -----
    titulo_secao(c, "PEDIDOS DO DIA", y)
    y -= 15
    y = cabecalho_tabela_dia(c, y)

    for i, p in enumerate(do_dia):
        if y < 80:                       # acabou o espaço: fecha a página e abre outra
            desenhar_rodape(c, rodape_texto)
            c.showPage()
            desenhar_cabecalho_curto(c, f"Relatório do dia {data_texto}")
            y = cabecalho_tabela_dia(c, altura - 70)

        custo = p.get("custo_filamento", 0) + p.get("custo_energia", 0)
        c.setFillColor(colors.white if i % 2 == 0 else hexcor(COR_FUNDO))
        c.rect(MARGEM, y - 22, largura - 2 * MARGEM, 22, fill=1, stroke=0)
        c.setFillColor(hexcor(COR_TEXTO))
        c.setFont("Helvetica", 9)
        c.drawString(COL_ID, y - 15, str(p["id"]))
        c.drawString(COL_PECA, y - 15, p["peça"][:26])
        c.drawString(COL_SOLIC, y - 15, p["solicitante"][:22])
        c.drawRightString(COL_GRAMAS, y - 15, f"{p['gramas']:.0f} g")
        c.drawRightString(COL_CUSTO, y - 15, formatar_real(custo))
        c.setFont("Helvetica-Bold", 9)
        c.drawRightString(COL_PRECO, y - 15, formatar_real(p["preço"]))
        y -= 22

    c.setStrokeColor(hexcor(COR_BORDA))
    c.setLineWidth(0.8)
    c.line(MARGEM, y, largura - MARGEM, y)

    # ----- Cartão de resumo (consumo à esquerda, financeiro à direita) -----
    altura_resumo = 135
    if y < altura_resumo + 90:           # não cabe nesta página: vai para a próxima
        desenhar_rodape(c, rodape_texto)
        c.showPage()
        desenhar_cabecalho_curto(c, f"Relatório do dia {data_texto}")
        y = altura - 70
    y -= 35
    titulo_secao(c, "RESUMO DO DIA", y)
    y -= 15
    c.setFillColor(hexcor(COR_FUNDO))
    c.setStrokeColor(hexcor(COR_BORDA))
    c.roundRect(MARGEM, y - altura_resumo, largura - 2 * MARGEM, altura_resumo, 8,
                fill=1, stroke=1)

    x_e = MARGEM + 18
    x_e_valor = largura / 2 - 20
    x_d = largura / 2 + 10
    x_d_valor = largura - MARGEM - 18

    c.setFillColor(hexcor(COR_DESTAQUE))
    c.setFont("Helvetica-Bold", 8)
    c.drawString(x_e, y - 20, "CONSUMO")
    c.drawString(x_d, y - 20, "FINANCEIRO")

    linha_resumo(c, x_e, x_e_valor, y - 42, "Pedidos criados", str(len(do_dia)))
    linha_resumo(c, x_e, x_e_valor, y - 62, "Filamento usado", f"{total_gramas:.0f} g")
    linha_resumo(c, x_e, x_e_valor, y - 82, "Horas de impressão", f"{total_horas:.1f} h")
    linha_resumo(c, x_e, x_e_valor, y - 102, "Concluídos no dia", str(concluídos))
    linha_resumo(c, x_e, x_e_valor, y - 122, "Cancelados no dia", str(cancelados))

    linha_resumo(c, x_d, x_d_valor, y - 42, "Gasto com filamento", formatar_real(total_filamento))
    linha_resumo(c, x_d, x_d_valor, y - 62, "Gasto com energia", formatar_real(total_energia))
    linha_resumo(c, x_d, x_d_valor, y - 82, "GASTO TOTAL", formatar_real(total_custo), True)
    linha_resumo(c, x_d, x_d_valor, y - 102, "Valor cobrado", formatar_real(total_receita))
    linha_resumo(c, x_d, x_d_valor, y - 122, "LUCRO", formatar_real(lucro), True)

    desenhar_rodape(c, rodape_texto)
    c.save()
    return caminho


def listar_todos_pedidos(pedidos):
    # Como listar_fila, mas mostra TODOS os pedidos (na fila, concluídos e cancelados)
    if not pedidos:
        print("Nenhum pedido cadastrado.")
        return

    for p in pedidos:
        data = formatar_data(p["data"]) if "data" in p else "sem data"
        print(f"[{p['id']}] {data} - {p['solicitante']} - {p['peça']} - "
              f"R$ {p['preço']:.2f} - {p['status']}")


def escolher_pedido_para_pdf(rolos, pedidos):
    # Opção do menu: o usuário escolhe um pedido e o PDF do orçamento é gerado
    if not pdf_disponivel():
        return
    if not pedidos:
        print("Nenhum pedido cadastrado.")
        return

    listar_todos_pedidos(pedidos)
    texto = input("\nId do pedido (Enter para voltar): ").strip()
    if texto == "":
        print("Nada foi gerado.")
        return
    id_pedido = converter_inteiro(texto)
    if id_pedido is None:
        print("Digite apenas números!")
        return

    pedido = buscar_pedido(pedidos, id_pedido)
    if pedido is None:
        print("Pedido não encontrado.")
        return

    rolo = buscar_rolo(rolos, pedido["rolo_id"])
    caminho = gerar_pdf_orcamento(pedido, rolo)
    print(f"PDF salvo em: {caminho}")


def pedir_relatorio_dia(pedidos):
    # Opção do menu: pergunta a data e gera o relatório
    if not pdf_disponivel():
        return

    texto = input("Data do relatório (dd/mm/aaaa, Enter = hoje): ").strip()
    if texto == "":
        data_iso = date.today().isoformat()
    else:
        try:
            # strptime lê o texto conforme o formato: %d = dia, %m = mês, %Y = ano
            data_iso = datetime.strptime(texto, "%d/%m/%Y").date().isoformat()
        except ValueError:
            print("Data inválida. Use o formato dd/mm/aaaa.")
            return

    caminho = gerar_relatorio_dia(pedidos, data_iso)
    if caminho is None:
        print("Nenhum pedido registrado nessa data.")
    else:
        print(f"Relatório salvo em: {caminho}")

# ======================================================


def ajustar_estoque(rolos):
    # Corrige as gramas restantes de um rolo (ex.: o usuário pesou o rolo e viu outro valor).
    # Para REPOR com um rolo novo, use "Cadastrar novo Material".
    if not rolos:
        print("Nenhum rolo cadastrado.")
        return False

    listar_estoque(rolos)
    print("\nObs.: as gramas dos pedidos na fila já foram descontadas do rolo.")
    texto = input("\nId do rolo a ajustar (Enter para voltar): ").strip()
    if texto == "":
        print("Nada foi alterado.")
        return False

    id_rolo = converter_inteiro(texto)
    if id_rolo is None:
        print("Digite apenas números!")
        return False

    rolo = buscar_rolo(rolos, id_rolo)
    if rolo is None:
        print("Rolo não encontrado.")
        return False

    novo_valor = perguntar_número(
        f"Gramas restantes do rolo {rolo['id']} (agora: {rolo['gramas_restantes']:.0f} g)",
        aceita_zero=True)

    # O preço por grama usa o peso inicial, então o rolo não pode ter mais que isso
    if novo_valor > rolo["peso_inicial"]:
        print(f"O rolo começou com {rolo['peso_inicial']:.0f} g e não pode ter mais que isso.")
        return False

    rolo["gramas_restantes"] = novo_valor
    print(f"Rolo {rolo['id']} agora tem {novo_valor:.0f} g.")
    return True


def explicar_cody():
    print("\n=== O que é o CODY ===")
    print("O CODY ajuda a organizar um laboratório de impressão 3D.")
    print("Ele controla o estoque de filamento, calcula o preço das peças,")
    print("guarda a fila de pedidos e gera PDFs.\n")
    print("Projeto de Computação para Engenharia da Universidade de Brasília,")
    print("desenvolvido pelos estudantes Israel Rodrigues e Lidiany Pereira.\n")
    print("Como usar, na ordem mais comum:")
    print("1. Cadastre os rolos de filamento (opção 2).")
    print("2. Crie um pedido (opção 4): o CODY calcula filamento + energia + margem de lucro")
    print("   e desconta as gramas do rolo escolhido.")
    print("3. Quando a peça ficar pronta, conclua o pedido (opção 7).")
    print("4. Se o pedido for desistido, cancele (opção 8): as gramas voltam para o rolo.")
    print("5. Gere o PDF do orçamento (opção 9) e o relatório de gastos do dia (opção 10).\n")
    print("Dicas:")
    print("- Nos valores em dinheiro e peso pode usar vírgula (0,85).")
    print("- Quando aparecer [atual: ...], apertar Enter mantém o valor.")
    print("- Rolos com 10% ou menos do peso inicial aparecem com aviso de estoque baixo.")
    print("- Tudo é salvo automaticamente no arquivo dados.json.")
    print("- Os PDFs ficam na pasta pdfs.")


# Menu
def menu():
    # Carrega o que estava salvo (ou tudo vazio, na primeira vez)
    rolos, configurações, pedidos = carregar_dados()

    while True:
        print("\n----- Seja Bem-Vindo ao CODY -----")
        print("Seu assistente do Laboratório de Impressão 3D\n")

        print("ESTOQUE")
        print("   1. Verificar Estoque")
        print("   2. Cadastrar novo Material")
        print("   3. Ajustar Estoque de um Rolo")
        print("PEDIDOS")
        print("   4. Criar Pedido")
        print("   5. Ver Fila de Pedidos")
        print("   6. Ver Todos os Pedidos")
        print("   7. Concluir Impressão")
        print("   8. Cancelar Pedido")
        print("PDF E RELATÓRIOS")
        print("   9. Gerar PDF de Orçamento")
        print("  10. Relatório de Gastos do Dia (PDF)")
        print("OUTROS")
        print("  11. Explicação do Cody")
        print("  12. Sair do Programa")

        texto_opcao = input("\nEscolha um número (1-12): ").strip()
        opcao = converter_inteiro(texto_opcao)   # None se não for um número inteiro

        if opcao is None:
            print("\nDigite apenas números!")
            continue

        match opcao:

            case 1:
                print("\nOpa chefe! Vamos verificar seu estoque!")
                listar_estoque(rolos)    # mostra os rolos cadastrados

            case 2:
                print("\nCadastro de novo material")
                cadastrar_rolo(rolos)   # pede os dados e adiciona o rolo à lista
                salvar_dados(rolos, configurações, pedidos)   # grava logo depois da mudança

            case 3:
                print("\nAjuste de estoque")
                # Só salva se algo mudou
                if ajustar_estoque(rolos):
                    salvar_dados(rolos, configurações, pedidos)

            case 4:
                print("\nVamos criar um pedido!")
                criar_pedido(rolos, pedidos, configurações)
                # Salva sempre, até se o pedido foi recusado: as configurações
                # que o usuário atualizou durante as perguntas também ficam guardadas
                salvar_dados(rolos, configurações, pedidos)

            case 5:
                print("\nFila de pedidos:")
                listar_fila(pedidos)

            case 6:
                print("\nTodos os pedidos:")
                listar_todos_pedidos(pedidos)

            case 7:
                print("\nVamos concluir uma impressão!")
                if concluir_impressao(pedidos):
                    salvar_dados(rolos, configurações, pedidos)

            case 8:
                print("\nVamos cancelar um pedido!")
                # Só salva se algo mudou (o pedido e o rolo foram alterados)
                if cancelar_pedido(rolos, pedidos):
                    salvar_dados(rolos, configurações, pedidos)

            case 9:
                print("\nGerar PDF de orçamento")
                escolher_pedido_para_pdf(rolos, pedidos)

            case 10:
                print("\nRelatório de gastos do dia")
                pedir_relatorio_dia(pedidos)

            case 11:
                explicar_cody()

            case 12:
                print("\nEncerrando o CODY. Até logo!")
                break

            case _:
                print("\nEscolha um número de 1 a 12.")


menu()
