import comunicacao as com
import customtkinter as ctk
from time import sleep
from tkinter import filedialog, END
import tkinter as tk
import json
import os
import ProgramacaoTXT as programa


Sequencia_temporaria = {}
count_passos = 0
nome_arquivo = ""
referencia_global_servos = {1: 90, 2: 90, 3: 90, 4: 90, 5: 90, 6: 90}

# Função para ler um arquivo JSON de sequência e enviar os comandos seriais correspondentes para o Arduino, com tratamento de erros e mensagens informativas para o usuário
def rodar_arquivo():
    try:
        # Abre uma caixa de diálogo para escolher o arquivo JSON de sequência a ser executado
        caminho_arquivo = filedialog.askopenfilename(defaultextension="json",
                                                     filetypes=[("arquivo JSON", "*.json")],
                                                     title="Abrir Sequência")
        
        # Verifica se o usuário cancelou a operação de abrir o arquivo (caminho_arquivo vazio) e retorna sem fazer nada
        if not caminho_arquivo:
            return
        
        if com.serial_connection and com.serial_connection.is_open:
            # Abre o arquivo JSON escolhido para leitura
            with open(caminho_arquivo, "r") as f:
                sequencia = json.load(f)
                for passo, valores in sequencia.items(): # Percorre cada passo da sequência e os valores dos servos correspondentes
                    for id_servo, valor in valores.items(): # Percorre cada servo e seu valor 
                        com.enviar_comando_serial(id_servo, valor) # Envia o comando serial
                        sleep(0.5)  # Pequena pausa entre os comandos para evitar sobrecarga
                    sleep(1)  # Pausa entre os passos  
            return ["Sucesso", "Sequência Iniciada!"]  
        else:
            return ["Aviso", "Nenhuma conexão ativa. Conecte-se a uma porta COM para rodar a sequência."]
            # Exibe uma caixa de aviso informando que não há conexão ativa para rodar a sequência do arquivo
    except Exception as e:
        return ["Erro", f"Erro ao ler arquivo: {str(e)}"]
    
def abrir_arquivo_txt(campo_codigo, linhas_num):
    global nome_arquivo
    try:
        # 1. Caixa de diálogo (tkinter.filedialog ainda é o padrão usado com CTK)
        caminho_arquivo = filedialog.askopenfilename(
            defaultextension="txt",
            filetypes=[("Arquivo de Texto", "*.txt")],
            title="Abrir Sequência ROBIX"
        )
        
        if not caminho_arquivo:
            return None # Usuário cancelou
            
        nome_arquivo = os.path.basename(caminho_arquivo)

        # 2. Leitura do arquivo (Independente da Serial)
        # É boa prática abrir o arquivo fora de condicionais de hardware
        with open(caminho_arquivo, "r", encoding="utf-8") as f:
            conteudo = f.read() # Lemos o texto completo de uma vez

        # 3. Atualização dos Widgets CustomTkinter
        # CTkTextbox usa índices similares ao tk.Text ("1.0", ctk.END)
        campo_codigo.delete("1.0", ctk.END)
        campo_codigo.insert("1.0", conteudo)
        
        # 4. Sincroniza a numeração de linhas
        # Passamos para o seu módulo 'programa' processar a lógica
        programa.atualizar_numeracao_linhas(campo_codigo, linhas_num)

        return ["Sucesso", f"Arquivo '{nome_arquivo}' carregado com sucesso!"]
        
    except Exception as e:
        # Se houver erro na leitura (ex: arquivo corrompido), evitamos o crash
        return ["Erro", f"Falha ao ler arquivo: {str(e)}"]

def salvar_arquivo(tipo_arquivo, campo_codigo):
    global count_passos
    # Verifica se não tem alguma sequência temporária para evitar de criar um arquivo vazio
    if tipo_arquivo == "json" and (not Sequencia_temporaria): 
      #messagebox.showwarning("Aviso", "Nenhuma sequência para salvar.")
      return ["Aviso", "Nenhuma sequência para salvar."]
    
    # Abre uma caixa de diálogo para escolher o local e nome do arquivo JSON a ser salvo
    caminho_arquivo = filedialog.asksaveasfilename(defaultextension=tipo_arquivo,
                                                   filetypes=[("arquivo "+tipo_arquivo.upper(),
                                                                "*."+tipo_arquivo.upper())],
                                                   title="Salvar Sequência")
    
    # Verifica se o usuário cancelou a operação de salvar (caminho_arquivo vazio) e limpa a sequência temporária e o contador de passos
    if not caminho_arquivo:
        return

    if caminho_arquivo and tipo_arquivo == "json": # Verifica se o caminho do arquivo é válido antes de tentar salvar
        try:
            # Salva o dicionário da sequência temporária em um arquivo JSON
            with open(caminho_arquivo, "w") as f:
                json.dump(Sequencia_temporaria, f, indent=4)
            count_passos = 0
            Sequencia_temporaria.clear()
            # Exibe uma caixa de mensagem informando que a sequência foi salva com sucesso no local escolhido
            #messagebox.showinfo("Sucesso", f"Sequência salva com sucesso em '{caminho_arquivo}'.")
            return ["Sucesso", f"Sequência salva com sucesso em '{caminho_arquivo}'."]
        except Exception as e:
            # Exibe uma caixa de erro informando que houve um problema ao salvar o arquivo 
            #messagebox.showerror("Erro", f"Erro ao salvar arquivo: {str(e)}")
            return ["Erro", f"Erro ao salvar arquivo: {str(e)}"]
    
    if caminho_arquivo and tipo_arquivo == "txt":
        try:
            conteudo = campo_codigo.get("1.0", tk.END)
            
            if not conteudo.strip():
                return ["Aviso", "O Campo de texto está vazio. Nada para salvar"]

            with open(caminho_arquivo, "w", encoding="utf-8") as f:
                f.write(conteudo)
            
                return ["Sucesso", f"Sequência salva com sucesso em '{caminho_arquivo}'."]

        except Exception as e:
            return ["Erro", f"Erro ao salvar arquivo: {str(e)}"]
        
def adicionar_passo(servos_lista):
    global referencia_global_servos, count_passos
    valores_alterados = {}

    if com.serial_connection and com.serial_connection.is_open:
        # Percorre os sliders físicos da interface
        for servo in servos_lista:
            valor_atual = int(servo.slider.get())
            
            # COMPARAÇÃO CONTRA A MEMÓRIA GLOBAL (Independente de passos anteriores)
            if valor_atual != referencia_global_servos[servo.id_servo]:
                # Registra o novo valor
                valores_alterados[servo.id_servo] = valor_atual
                
                # ATUALIZA A MEMÓRIA: Agora a nova referência "oficial" é esta
                referencia_global_servos[servo.id_servo] = valor_atual
        
        # Só cria o passo se algum servo saiu da sua última posição "oficial"
        if valores_alterados:
            count_passos += 1
            Sequencia_temporaria[f"Passo {count_passos}"] = valores_alterados
            return ["Sucesso", f"Passo {count_passos}: {len(valores_alterados)} motor(es) atualizado(s)."]
        else:
            return ["Aviso", "Nenhum motor foi alterado em relação ao estado atual do robô."]
    else:
        return ["Aviso", "Conecte a serial para gravar."]