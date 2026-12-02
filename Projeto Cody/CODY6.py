import json  # biblioteca padrão: guarda listas e dicionários em arquivo e lê de volta
import os    # usada para ver se o arquivo já existe

# Nome do arquivo onde os dados ficam guardados (maiúsculas = valor fixo, que não muda)
ARQUIVO = "dados.json"
# Textos de status dos pedidos (valores fixos, por isso em maiúsculas).
# Usar sempre estas constantes evita erro de digitação nas comparações
STATUS_NA_FILA = "na fila"
STATUS_CONCLUÍDO = "concluído"
STATUS_CANCELADO = "cancelado"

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
    # Pede ao usuário os dados do rolo
    # .strip() tira espaços sobrando; .upper() deixa o material em maiúsculas
    material = input("Material (PLA, PETG...): ").strip().upper()
    cor = input("Cor: ").strip()
    preço = float(input("Preço pago (R$): "))
    peso = float(input("Peso inicial (g): "))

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

def listar_estoque(rolos):
    # Se a lista estiver vazia, avisa e sai da função
    if not rolos:
        print("Nenhum rolo cadastrado.")
        return

     # Percorre a lista e mostra uma linha por rolo
    for r in rolos:
        print(f"[{r['id']}] {r['material']} {r['cor']} - "
              f"{r['gramas_restantes']:.0f} g restantes")

# Orçamento
def perguntar_número(texto, atual=None):    # Ex: Preço do kWh (R$)
    # Pergunta um número ao usuário.
    # Se já existe um valor atual, mostra entre colchetes e, se o usuário
    # só apertar Enter, mantém esse valor.
    if atual is None:
        resposta = input(f"{texto}: ").strip()
    else:
        resposta = input(f"{texto} [atual: {atual}]: ").strip()
        if resposta == "":
            return atual

    # Troca vírgula por ponto, porque no Brasil se digita 0,85 e o float() só entende 0.85
    return float(resposta.replace(",", "."))

def pedir_configurações(configurações):
    # .get() devolve None se a chave ainda não existe (primeira vez),
    # e devolve o valor guardado se já existe.
    # A função altera o dicionário que recebeu, sem precisar de return.
    configurações["potência_w"] = perguntar_número(
        "Potência da impressora (W)", configurações.get("potência_w"))
    configurações["preço_kwh"] = perguntar_número(
        "Preço do kWh (R$)", configurações.get("preço_kwh"))
    configurações["margem_percentual"] = perguntar_número(
        "Margem de lucro (%)", configurações.get("margem_percentual"))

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
    solicitante = input("Nome do solicitante: ").strip()
    peça = input("Nome da peça: ").strip()
    gramas = perguntar_número("Gramas da peça")
    horas = perguntar_número("Horas de impressão")

    # Mostra o estoque e pede o id do rolo
    print("\nRolos disponíveis:")
    listar_estoque(rolos)
    id_rolo = int(input("Id do rolo: "))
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
        "solicitante": solicitante,
        "peça": peça,
        "gramas": gramas,
        "horas": horas,
        "rolo_id": rolo["id"],   # guarda só o id do rolo, e não o rolo inteiro
        "preço": preço,          # valor calculado na hora, não muda se o kWh mudar depois
        "status": STATUS_NA_FILA,
    }
    pedidos.append(pedido)
    # Desconta as gramas do pedido do rolo, para o próximo pedido já enxergar o que sobrou
    rolo["gramas_restantes"] = rolo["gramas_restantes"] - gramas

    print(f"Pedido {pedido['id']} criado!")
    print(f"Sobraram {rolo['gramas_restantes']:.0f} g no rolo {rolo['id']}.")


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
    if not texto.isdigit():
        print("Digite apenas números!")
        return False

    # Procura só entre os pedidos da fila
    pedido = buscar_pedido(na_fila, int(texto))
    if pedido is None:
        print("Esse pedido não está na fila.")
        return False

    pedido["status"] = STATUS_CONCLUÍDO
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
    if not texto.isdigit():
        print("Digite apenas números!")
        return False

    # Procura só entre os pedidos da fila
    pedido = buscar_pedido(na_fila, int(texto))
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

    print(f"Pedido {pedido['id']} cancelado!")
    print(f"O rolo {rolo['id']} voltou a ter {rolo['gramas_restantes']:.0f} g.")
    return True

# Menu
def menu():
    # Carrega o que estava salvo (ou tudo vazio, na primeira vez)
    rolos, configurações, pedidos = carregar_dados()

    while True:
        print("\n----- Seja Bem-Vindo ao CODY -----")
        print("Seu assistente do Laboratório de Impressão 3D\n")

        print("1. Verificar Estoque")
        print("2. Cadastrar novo Material")
        print("3. Criar Pedido")
        print("4. Ver Fila de Pedidos")
        print("5. Concluir Impressão")
        print("6. Cancelar Pedido")
        print("7. Explicação do Cody")
        print("8. Sair do Programa")

        opcao = input("\nEscolha um número (1-8): ")

        if not opcao.isdigit():
            print("\nDigite apenas números!")
            continue

        opcao = int(opcao)

        match opcao:

            case 1:
                print("\nOpa chefe! Vamos verificar seu estoque!")
                listar_estoque(rolos)    # mostra os rolos cadastrados

            case 2:
                print("\nCadastro de novo material")
                cadastrar_rolo(rolos)   # pede os dados e adiciona o rolo à lista
                salvar_dados(rolos, configurações, pedidos)   # grava logo depois da mudança

            case 3:
                print("\nVamos criar um pedido!")
                criar_pedido(rolos, pedidos, configurações)
                # Salva sempre, até se o pedido foi recusado: as configurações
                # que o usuário atualizou durante as perguntas também ficam guardadas
                salvar_dados(rolos, configurações, pedidos)

            case 4:
                print("\nFila de pedidos:")
                listar_fila(pedidos)

            case 5:
                print("\nVamos concluir uma impressão!")
                if concluir_impressao(pedidos):
                    salvar_dados(rolos, configurações, pedidos)

            case 6:
                print("\nVamos cancelar um pedido!")
                # Só salva se algo mudou (o pedido e o rolo foram alterados)
                if cancelar_pedido(rolos, pedidos):
                    salvar_dados(rolos, configurações, pedidos)

            case 7:
                print("\nOlá! Eu sou o CODY, seu assistente de laboratório.")

            case 8:
                print("\nEncerrando o CODY. Até logo!")
                break

            case _:
                print("\nEscolha um número de 1 a 8.")


menu()
