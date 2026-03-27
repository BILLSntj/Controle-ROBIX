import re
import time
import tkinter as tk
import comunicacao as com
import threading

def lexer(conteudo_texto):
    tokens = []
    padrao = r"([a-zA-Z_]\w*)|(\d+\.?\d*)|(\{)|(\})|(\()|(\))"
    
    for i, linha in enumerate(conteudo_texto.split('\n')):
        linha = linha.strip()
        if not linha or linha.startswith('#'): continue
        
        partes = re.findall(padrao, linha)
        tokens_linha = []
        for p in partes:
            if p[0]: tokens_linha.append(p[0].lower()) # Palavra
            elif p[1]: tokens_linha.append(p[1])       # Número
            elif p[2]: tokens_linha.append("{")
            elif p[3]: tokens_linha.append("}")
            elif p[4]: tokens_linha.append("(")        
            elif p[5]: tokens_linha.append(")")        
            
        if tokens_linha:
            tokens.append({"linha": i + 1, "dados": tokens_linha})
    return tokens

def parser(lista_tokens):
    programa = {"functions": {}, "principal": []}
    contexto = "principal"
    nome_func_atual = None

    for item in lista_tokens:
        dados = item["dados"]
        cmd = dados[0]

        # Início da declaração: function nome {
        if cmd == "function":
          nome_f = dados[1]
          if nome_f in ["move", "sleep", "function"]:
            return None, f"Erro: '{nome_f}' é uma palavra reservada e não pode ser nome de função."
          if len(dados) >= 4 and dados[2] == "(" and dados[3] == ")":
            contexto = "function"
            nome_func_atual = nome_f
            programa["functions"][nome_func_atual] = []
            continue
          else:
            return None, f"Erro na linha {item['linha']}: Sintaxe de função incorreta. Use function {nome_f}()"
            
        # Ignora a chave de abertura se ela vier sozinha em uma linha
        if cmd == "{": continue 

        # Final da função: }
        if cmd == "}":
            contexto = "principal"
            continue

        # Tradução dos comandos (Ex: move, sleep, call)
        instrucao = {}
        if cmd == "move":
          try:
            servo = int(dados[2])
            posicao = int(dados[3])
                
            instrucao = {"tipo": "MOVE", "servo": servo, "posicao": posicao}
          except (ValueError, IndexError):
            return None, f"Erro na linha {item['linha']}: Formato move(servo, pos) incorreto."
          
        elif cmd == "sleep":
          try:
            float(dados[2])
            instrucao = {"tipo": "SLEEP", "tempo": float(dados[1])}
          except:
             return None, f"Erro na linha {item['linha']}: O parâmetro de {cmd} deve ser float!"
          
        elif cmd in programa["functions"]:
            # Verifica se tem o () após o nome da função
            if len(dados) >= 3 and dados[1] == "(" and dados[2] == ")":
                instrucao = {"tipo": "CALL", "nome": cmd}
            else:
                return None, f"Erro na linha {item['linha']}: Chame a função como {cmd}()"
        else:
          return None, f"Erro na linha {item['linha']}: Comando ou Função '{cmd}' não reconhecida."
        
        # Onde salvar?
        if contexto == "principal":
            programa["principal"].append(instrucao)
        else:
            programa["functions"][nome_func_atual].append(instrucao)

    return programa, "Sucesso"

def atualizar_numeracao_linhas(campo_codigo, linhas_num, event=None):
    # Pega a contagem de linhas atual do campo_codigo
    contagem_linhas = campo_codigo.get("1.0", tk.END).count('\n')
    
    # Habilita o widget de números para edição temporária
    linhas_num.config(state='normal')
    linhas_num.delete("1.0", tk.END)
    
    # Gera a string de números (1, 2, 3...)
    numeros = "\n".join(str(i) for i in range(1, contagem_linhas + 1))
    
    linhas_num.insert("1.0", numeros)
    # Alinha o texto à direita e desabilita novamente
    linhas_num.tag_add("right", "1.0", tk.END)
    linhas_num.config(state='disabled')

def sincronizar_scroll(linhas_num, campo_codigo, *args):
    # Faz com que ambos os widgets rolem juntos
    if args:
      linhas_num.yview(*args)
      campo_codigo.yview(*args)

