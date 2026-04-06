import re
import time
import tkinter as tk
import customtkinter as ctk
import comunicacao as com
import threading

def lexer(conteudo_texto):
    tokens = []
    # Padrão atualizado para incluir vírgulas, facilitando move(1, 90)
    padrao = r"([a-zA-Z_]\w*)|(\d+\.?\d*)|(\{)|(\})|(\()|(\))|(,)"
    
    # Remove espaços em branco extras que podem vir do CTkTextbox
    linhas = conteudo_texto.split('\n')
    
    for i, linha in enumerate(linhas):
        linha = linha.strip()
        if not linha or linha.startswith('#'): 
            continue
        
        partes = re.findall(padrao, linha)
        tokens_linha = []
        
        for p in partes:
            if p[0]: tokens_linha.append(p[0].lower()) # Comando/Nome
            elif p[1]: tokens_linha.append(p[1])       # Número
            elif p[2]: tokens_linha.append("{")
            elif p[3]: tokens_linha.append("}")
            elif p[4]: tokens_linha.append("(")        
            elif p[5]: tokens_linha.append(")")
            # p[6] seria a vírgula, que ignoramos para simplificar o parser
            
        if tokens_linha:
            tokens.append({"linha": i + 1, "dados": tokens_linha})
            
    return tokens

def parser(lista_tokens):
    programa = {"functions": {}, "principal": []}
    contexto = "principal"
    nome_func_atual = None
    
    # Palavras que o usuário não pode usar como nome de função
    RESERVADAS = ["move", "sleep", "function", "if", "else", "while"]

    for item in lista_tokens:
        dados = item["dados"]
        num_linha = item["linha"]
        cmd = dados[0]

        # 1. DEFINIÇÃO DE FUNÇÃO: function nome() {
        if cmd == "function":
            try:
                nome_f = dados[1]
                if nome_f in RESERVADAS:
                    return None, f"Linha {num_linha}: '{nome_f}' é reservada."
                
                # Verifica sintaxe: function nome ( )
                if "(" in dados and ")" in dados:
                    contexto = "function"
                    nome_func_atual = nome_f
                    programa["functions"][nome_func_atual] = []
                    continue
                else:
                    return None, f"Linha {num_linha}: Use 'function {nome_f}()'."
            except IndexError:
                return None, f"Linha {num_linha}: Nome da função ausente."

        # 2. BLOCOS
        if cmd == "{": continue 
        if cmd == "}":
            contexto = "principal"
            nome_func_atual = None
            continue

        # 3. COMANDOS DE MOVIMENTO E FLUXO
        instrucao = {}
        
        # COMANDO: move(servo, posicao)
        if cmd == "move":
            try:
                # Busca os números dentro dos parênteses
                # Formato esperado: move ( 1 90 ) - a vírgula foi limpa no lexer
                params = [d for d in dados if d.replace('.','',1).isdigit()]
                servo = int(params[0])
                posicao = float(params[1])
                instrucao = {"tipo": "MOVE", "servo": servo, "posicao": posicao, "linha": num_linha}
            except (ValueError, IndexError):
                return None, f"Linha {num_linha}: Erro em move(servo, pos)."

        # COMANDO: sleep(tempo)
        elif cmd == "sleep":
            try:
                params = [d for d in dados if d.replace('.','',1).isdigit()]
                tempo = float(params[0])
                instrucao = {"tipo": "SLEEP", "tempo": tempo, "linha": num_linha}
            except (ValueError, IndexError):
                return None, f"Linha {num_linha}: Erro em sleep(tempo)."

        # CHAMADA DE FUNÇÃO: nome_func()
        elif cmd in programa["functions"]:
            if "(" in dados and ")" in dados:
                instrucao = {"tipo": "CALL", "nome": cmd, "linha": num_linha}
            else:
                return None, f"Linha {num_linha}: Use {cmd}() para chamar."
        
        else:
            return None, f"Linha {num_linha}: Comando '{cmd}' desconhecido."

        # 4. ARMAZENAMENTO NO CONTEXTO CORRETO
        if instrucao:
            if contexto == "principal":
                programa["principal"].append(instrucao)
            elif nome_func_atual:
                programa["functions"][nome_func_atual].append(instrucao)

    return programa, "Sucesso"

def atualizar_numeracao_linhas(campo_codigo, linhas_num, event=None):
    # Pega a contagem de linhas atual do campo_codigo
    contagem_linhas = campo_codigo.get("1.0", tk.END).count('\n')
    
    # Habilita o widget de números para edição temporária
    linhas_num.configure(state='normal')
    linhas_num.delete("1.0", tk.END)
    
    # Gera a string de números (1, 2, 3...)
    numeros = "\n".join(str(i) for i in range(1, contagem_linhas + 1))
    
    linhas_num.insert("1.0", numeros)
    # Alinha o texto à direita e desabilita novamente
    linhas_num.tag_add("right", "1.0", tk.END)
    linhas_num.configure(state='disabled')
    #sincronizar_scroll(event, linhas_num, campo_codigo)

def sincronizar_scroll(event, linhas_num, campo_codigo):
    """Acessa o motor interno do Tkinter para forçar o sincronismo"""
    if event.delta:
        # Move o widget de linhas na mesma quantidade do evento do mouse
        linhas_num._textbox.yview_scroll(int(-1*(event.delta/120)), "units")
    # Para Linux
    else:
        if event.num == 4:
            linhas_num._textbox.yview_scroll(-1, "units")
        elif event.num == 5:
            linhas_num._textbox.yview_scroll(1, "units")