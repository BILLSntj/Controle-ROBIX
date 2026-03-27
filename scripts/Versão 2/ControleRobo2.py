import comunicacao as com
import Componentes as comp
import manipulacao_arquivos as manarq
import navegar_servos as nav
import ProgramacaoTXT as programa
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
from time import sleep
import threading
import os
import sys

serial_connection = None #Variável global para armazenar a conexão serial ativa

executando_loop = False #Flag para controlar a thread de execução do loop da sequência

font_button = ("Arial", 12, "bold") #Configuração de fonte para os botões da toolbar
font_labelFrame = ("Arial", 10, "bold") #Configuração de fonte para os LabelFrames
font_button_conexao = ("Arial", 10, "bold") #Configuração de fonte para o botão de conexão

id_slider = 0

#Função para atualizar a lista de portas COM ativas no Windows
def atualizar_portas():
    lista_portas = com.listar_portas()
    
    combo_portas['values'] = lista_portas
   
    if lista_portas:
        combo_portas.set(lista_portas[0]) # Seleciona a primeira encontrada
    else:
        combo_portas.set("") # Limpa se não houver nada

#Função para conectar ou desconectar da porta COM selecinada
def conectar_desconectar():
    if com.serial_connection is None: 
        porta = combo_portas.get() # Pega a porta selecionada no Combobox
        
        if porta:
            # Chama a função do outro arquivo
            if com.abrir_conexao(porta):
                com.iniciar_verificacao(alerta_desconexao)
                # Sucesso: Atualiza o botão para "Desconectar" (Vermelho)
                btn_conectar.config(text="Desconectar", bg="#FF0000", fg="white", activebackground="#FFB8B8")
                combo_portas.config(state="disabled")
                messagebox.showinfo("Conexão", f"Conectado com sucesso em {porta}")
            else:
                messagebox.showerror("Erro", "Não foi possível abrir a porta serial.")
        else:
            messagebox.showwarning("Aviso", "Nenhuma porta selecionada ou disponível.")
            
    else:
        # Se já estiver conectado, tenta fechar
        if com.fechar_conexao():
            # Sucesso: Volta o botão para "Conectar" (Azul)
            btn_conectar.config(text="Conectar", fg="white", bg="#0005FF", activebackground="#93BAFA")
            combo_portas.config(state="normal")
            messagebox.showinfo("Desconexão", "Desconectado com sucesso.")
        else:
            messagebox.showerror("Erro", "Falha ao encerrar a conexão.")

def alerta_desconexao():
    messagebox.showwarning("Erro de Hardware", "A conexão com o Arduino foi perdida!")

    btn_conectar.config(text="Conectar", fg="white", bg="#0005FF", activebackground="#93BAFA")

def adicionar_passo():
    #Lista com os servos
    servos_lista = servos

    resultado = manarq.adicionar_passo(servos_lista)

    disparar_gravacao_log()
    btn_converter_txt_slider.config(state="normal")

    if resultado:
      messagebox.showwarning(resultado[0], resultado[1])
    
    

def formata_dados_log(valores_servos):
  print(valores_servos)
  try:
    for id_servo, angulo in valores_servos.items():
      #Formata o texto para o comando esperado
      comando_texto = f"move({id_servo},{angulo})\n"
      escrever_preview(comando_texto)
      escrever_preview("sleep(1.0)\n")

  except Exception as e:
    print("Erro")

def escrever_preview(comando_texto):
    campo_preview.config(state="normal")   
    campo_preview.insert(tk.END, comando_texto)
    campo_preview.see(tk.END)
    campo_preview.config(state="disabled")

def disparar_gravacao_log():
    valores_servos = {}
    for passo, sequencia in manarq.Sequencia_temporaria.items():
        for id_servo, angulo in sequencia.items():
            valores_servos[id_servo] = angulo
    
    t = threading.Thread(target=formata_dados_log, args=(valores_servos,), daemon=True)
    t.start()

def converter_slider_txt():
  conteudo_preview = campo_preview.get("1.0", tk.END).strip()

  campo_codigo.delete("1.0", tk.END)
  campo_codigo.insert("1.0", conteudo_preview)

  selecionar_modo("texto")

  programa.atualizar_numeracao_linhas(campo_codigo, linhas_num)

  messagebox.showinfo("Conversão", "Sequência enviada para o Editor de Texto!")

# Função para salvar a sequência temporária em um arquivo JSON, com tratamento de erros e mensagens informativas para o usuário
def salvar_arquivo():
    if frame_modo_slider.winfo_viewable():
        tipo_arquivo = "json"
        resultado = manarq.salvar_arquivo(tipo_arquivo, campo_codigo)

        if resultado:
            tipo = resultado[0]
            message = resultado[1]
            if tipo == "Erro":
                messagebox.showerror(tipo, message)
            elif tipo == "Aviso":
                messagebox.showwarning(tipo, message)
            elif tipo == "Sucesso":
                btn_converter_txt_slider.config("disabled")
                messagebox.showinfo(tipo, message)
    
    if campo_codigo.winfo_viewable():
        tipo_arquivo = "txt"
        resultado = manarq.salvar_arquivo(tipo_arquivo, campo_codigo)

        if resultado:
            tipo = resultado[0]
            message = resultado[1]
            if tipo == "Erro":
                messagebox.showerror(tipo, message)
            elif tipo == "Aviso":
                messagebox.showwarning(tipo, message)
            elif tipo == "Sucesso":
                messagebox.showinfo(tipo, message)


def rodar_arquivo():
    resultado = manarq.rodar_arquivo()

    if resultado:  
      tipo = resultado[0]
      message = resultado[1]

      if tipo == "Erro":
          messagebox.showerror(tipo, message)
      elif tipo == "Aviso":
          messagebox.showwarning(tipo, message)
      
def exibir_abrir_arquivo():
    resultado = manarq.abrir_arquivo_txt(campo_codigo, linhas_num)

    if resultado:
      tipo = resultado[0]
      message = resultado[1]

      if tipo == "Erro":
        messagebox.showerror(tipo, message)
      elif tipo == "Sucesso":
        frame_modo_slider.pack_forget()
        frame_modo_texto.pack(fill="both", expand=True)
        btn_gravar.pack_forget()
        status_label.config(text="Modo: Editor de Texto", fg="yellow")
        messagebox.showinfo(tipo, message)


# Função para iniciar a execução do loop da sequência em uma thread separada, para não travar a interface gráfica
def  loop_sequencia_thread():
    global executando_loop
    if not executando_loop: # Verfica se a flag de execução é falsa
        executando_loop = True
        thread = threading.Thread(target=loop_sequencia, daemon=True) # Cria uma thread para executar a função de loop da sequência
        thread.start() # Inicia a thread
        status_label.config(text="Loop em execução!", fg="red") # Atualiza o status para indicar que o loop está em execução
        # Desabilita os botões de salvar, gravar, rodar arquivo e iniciar loop para evitar conflitos durante a execução do loop
        btn_salvar.config(state="disabled")
        btn_gravar.config(state="disabled")
        btn_rodar_arquivo.config(state="disabled")
        btn_loop.config(state="disabled")
    else:
        # Exibe uma caixa de mensagem informando que o loop da sequência já está em execução para evitar iniciar múltiplas threads de execução
        messagebox.showinfo("Loop", "A sequência já está em execução.")

# Função para ler um arquivo JSON e colocar em loop a sequência
def loop_sequencia():
    try:
        # Abre uma caixa de diálogo para escolher o arquivo JSON de sequência a ser executado em loop
        caminho_arquivo = filedialog.askopenfilename(defaultextension="json",
                                                     filetypes=[("arquivo JSON", "*.json")],
                                                     title="Abrir Sequência para Loop")
        
        global executando_loop

        if not caminho_arquivo: # Verifica se o usuário cancelou a operação de abrir o arquivo (caminho_arquivo vazio)
            executando_loop = False # Altera a flag de execução para falsa para garantir que o loop não seja iniciado
            status_label.config(text="Preparado para gravar!", fg="green") # Atualiza o status para indicar que está preparado para gravar
            # Habilita os botões de salvar, gravar, rodar arquivo e iniciar loop para permitir que o usuário possa usar as funcionalidades normalmente
            btn_salvar.config(state="normal")
            btn_gravar.config(state="normal")
            btn_rodar_arquivo.config(state="normal")
            btn_loop.config(state="normal")
            return
        
        # Abre o arquivo JSON escolhido para leitura e armazena a sequência em um dicionário
        with open(caminho_arquivo, "r") as f:
            sequencia = json.load(f)

        while executando_loop: # Enquanto a flag de execução for verdadeira, o loop da sequência continuará rodando
            if serial_connection and serial_connection.is_open:
                for passo, valores in sequencia.items(): # Percorre cada passo da sequência e os valores dos servos correspondentes
                    if not executando_loop: break # Verifica a flag de execução a cada passo para permitir que o loop seja interrompido rapidamente quando o usuário clicar no botão de parar
                    for id_servo, valor in valores.items(): # Percorre cada servo e seu valor
                        if not executando_loop: break # Verifica a flag de execução a cada comando para permitir que o loop seja interrompido rapidamente quando o usuário clicar no botão de parar
                        com.enviar_comando_serial(id_servo, valor)
                        sleep(0.5)  # Pequena pausa entre os comandos para evitar sobrecarga
                    sleep(1)  # Pausa entre os passos
                sleep(2)  # Pausa entre os loops
            else:
                # Exibe uma caixa de aviso informando que não há conexão ativa para rodar a sequência do arquivo em loop e interrompe o loop
                messagebox.showwarning("Aviso", "Nenhuma conexão ativa. Conecte-se a uma porta COM para rodar a sequência.")
                break    
    except Exception as e:
        # Exibe uma caixa de erro informando que houve um problema ao ler o arquivo ou enviar os comandos seriais durante a execução do loop da sequência e interrompe o loop
        messagebox.showerror("Erro", f"Erro ao ler arquivo: {str(e)}")
        return

# Função para parar a execução do loop da sequência
def parar_loop():
    global executando_loop
    if executando_loop: # Verifica se a flag de execução é verdadeira
        executando_loop = False # Altera a flag de execução para falsa para interromper o loop da sequência
        status_label.config(text="Preparado para gravar!", fg="green") # Atualiza o status para indicar que está preparado para gravar
        # Habilita os botões de salvar, gravar, rodar arquivo e iniciar loop para permitir que o usuário possa usar as funcionalidades normalmente após parar o loop
        btn_salvar.config(state="normal")
        btn_gravar.config(state="normal")
        btn_rodar_arquivo.config(state="normal")
        btn_loop.config(state="normal")
        # Exibe uma caixa de mensagem informando que o loop da sequência foi parado com sucesso
        messagebox.showinfo("Loop", "A sequência em loop foi parada.")
    else:
        # Exibe uma caixa de mensagem informando que nenhuma sequência em loop está em execução para evitar confusão ao tentar parar um loop que não foi iniciado
        messagebox.showinfo("Loop", "Nenhuma sequência em loop está em execução.")

def recurso_caminho(relativo):
    #Retorna o caminho absoluto para o recurso, funcionando no Dev e no PyInstaller
    try:
        # O PyInstaller cria uma pasta temporária e armazena o caminho em _MEIPASS
        base = sys._MEIPASS
    except Exception:
        base = os.path.abspath(".")
    return os.path.join(base, relativo)

def exibir_mudanca_slider(tipo_mudanca):
    if tipo_mudanca == "Up":
        resultado = nav.subir_valor_slider(servos)

        if resultado:
            messagebox.showinfo(resultado[0], resultado[1])
    elif tipo_mudanca == "Down":
        resultado = nav.descer_valor_slider(servos)

        if resultado:
            messagebox.showinfo(resultado[0], resultado[1])

def tecla_pressionada(event):
    if event.keysym == "Right":
        nav.deslocar_servo_direita(servos)
    elif event.keysym == "Left":
        nav.deslocar_servo_esquerda(servos)
    elif event.keysym == "Up":
        exibir_mudanca_slider(event.keysym)
    elif event.keysym == "Down":
        exibir_mudanca_slider(event.keysym)
    elif event.keysym.upper() == "S" and (event.state & 0x0004):
        salvar_arquivo()
    elif event.keysym.upper() == "G" and (event.state & 0x0004):
        adicionar_passo()
    elif event.keysym.upper() == "R" and (event.state & 0x0004):
        rodar_arquivo()
    elif event.keysym.upper() == "L" and (event.state & 0x0004):
        loop_sequencia_thread()
    elif event.keysym.upper() == "P" and (event.state & 0x0004):
        parar_loop()
    elif event.keysym.upper() == "Q" and (event.state & 0x0004):
        executar_script()

def selecionar_modo(modo):
    frame_selecao_inicial.pack_forget()
    frame_modo_slider.pack_forget()
    frame_modo_texto.pack_forget()

    if modo == "slider":
        frame_modo_texto.pack_forget()
        frame_modo_slider.pack(fill="both", expand=True)
        status_label.config(text="Modo: Instução Manual", fg="#69FA57")
        btn_gravar.config(state="normal")  
        btn_simular.config(state="disabled") 
        btn_abrir.config(state="disabled")
    elif modo =="texto":
        frame_modo_slider.pack_forget()
        frame_modo_texto.pack(fill="both", expand=True)
        btn_gravar.config(state="disabled")
        status_label.config(text="Modo: Editor de Texto", fg="yellow")
        btn_simular.config(state="normal") 
        btn_abrir.config(state="normal")

def executar_script():
    resultado = programa.executar_script_thread(campo_codigo)

    if resultado:
        messagebox.showwarning(resultado[0], resultado[1])

# Configuração da Janela
root = tk.Tk() # Cor de fundo clara para a janela principal
root.title("Controle ROBIX - Interface de Controle para Robô de 6 Servos")
root.configure(bg="#03013D")
root.bind("<Key>", tecla_pressionada) 
root.geometry("1280x750") # Tamanho da janela
try:
    caminho_logo = recurso_caminho("img//meu_logo.ico")
    root.iconbitmap(caminho_logo)
except Exception as e:
    print(f"Erro ao carregar logo: {e}")

# LabelFrame conforme sua imagem
frame_conexao = tk.LabelFrame(root, text="Conexão com porta COM", font=font_labelFrame, fg="white", 
                              borderwidth=0, relief="flat", background="#03013D", padx=10, pady=10)
frame_conexao.pack(padx=20, pady=20, fill="x")

tk.Label(frame_conexao, text="Porta COM:", font=("Arial", 12), bg="#03013D", fg="white").pack(side="left", padx=5)

# Combobox (Menu Suspenso)
combo_portas = ttk.Combobox(frame_conexao, width=15, state="readonly")
combo_portas.pack(side="left", padx=5)

# Botão Conectar
btn_conectar = tk.Button(frame_conexao, text="Conectar", font=font_button_conexao,
                         fg="white", bg="#0005FF", activebackground="#93BAFA", command=conectar_desconectar)
btn_conectar.pack(side="left", padx=5)

# Botão extra para atualizar a lista (caso você conecte o USB depois de abrir o app)
btn_refresh = tk.Button(frame_conexao, text="⭯", command=atualizar_portas, font=font_button_conexao,
                        bg="#0005FF", fg="white", activebackground="#93BAFA")
btn_refresh.pack(side="left", padx=5, anchor="center")

# Label para mostrar o status atual (inicialmente preparado para gravar)
status_label = tk.Label(frame_conexao, text="Preparado para gravar!", 
                        bg="#03013D", fg="#69FA57", font=("Arial", 10, "bold"),
                        height=1)
status_label.pack(side="right", padx=5)

# LabelFrame para barra de tarefas
frame_toolbar = tk.LabelFrame(root, text="Toolbar", borderwidth=3, font=font_labelFrame, fg="white",
                              background="#03013D", padx=10, pady=10)
frame_toolbar.pack(padx=20, pady=10, fill="x")

# Criando o botão "Novo" na Toolbar
btn_novo = tk.Menubutton(frame_toolbar, text="📄", bg="white", fg="blue", 
                         font=font_button, relief="raised", activebackground="lightblue")
comp.ToolTip(btn_novo, "Novo")

# Criando o menu que ficará "pendurado" no botão
menu_opcoes = tk.Menu(btn_novo, tearoff=0, bg="white", font=("Arial", 10))

# Adicionando as duas opções que você pediu
menu_opcoes.add_command(label="🎮 Instrução Manual (Sliders)", command=lambda: selecionar_modo("slider"))
menu_opcoes.add_command(label="⌨ Entrada por Texto", command=lambda: selecionar_modo("texto"))

# Conectando o menu ao botão
btn_novo["menu"] = menu_opcoes
btn_novo.pack(side="left", padx=10)

# Botão de salvar
btn_salvar = tk.Button(frame_toolbar, text="💾", bg="white", fg="blue", 
                       font=font_button, command=salvar_arquivo, activebackground="lightblue")
btn_salvar.pack(side="left", padx=10)
comp.ToolTip(btn_salvar, "Salvar sequência (Ctrl+S)") # Dica de ferramenta para o botão de salvar, indicando a função e o atalho de teclado correspondente

# Botão abrir arquivo txt
btn_abrir = tk.Button(frame_toolbar, text="📂", bg="white", fg="blue", 
                       font=font_button, command=exibir_abrir_arquivo,
                       activebackground="lightblue")
btn_abrir.pack(side="left", padx=10)
comp.ToolTip(btn_abrir, "Abrir arquivo txt (Ctrl+E)")

# Botão de rodar arquivo
btn_rodar_arquivo = tk.Button(frame_toolbar, text="⌯⌲", width=2, bg="white", fg="purple", 
                              font=font_button, command=rodar_arquivo, activebackground="#CBC3E3")
btn_rodar_arquivo.pack(side="left", padx=10)
comp.ToolTip(btn_rodar_arquivo, "Rodar arquivo (Ctrl+R)")

# Botão de loop da sequência
btn_loop = tk.Button(frame_toolbar, text="✓", bg="white", fg="green", 
                    font=font_button, command=loop_sequencia_thread, activebackground="lightgreen")
btn_loop.pack(side="left", padx=10)
comp.ToolTip(btn_loop, "Iniciar loop (Ctrl+L)")

# Botão de parar o loop
btn_parar = tk.Button(frame_toolbar, text="✗", bg="white", fg="red", 
                                font=font_button, command=parar_loop, activebackground="#FF7F7F")
btn_parar.pack(side="left", padx=10)
comp.ToolTip(btn_parar, "Parar loop (Ctrl+P)")

# Botão de gravar passo
btn_gravar = tk.Button(frame_toolbar, text="🔴", bg="white", fg="red",
                        font=font_button, command=adicionar_passo, activebackground="#FFA07A")
btn_gravar.pack(side="left", padx=10)
comp.ToolTip(btn_gravar, "Gravar (Ctrl+G)")

btn_simular = tk.Button(frame_toolbar, text="▶", bg="white", fg="green",
                        font=font_button, command=executar_script, 
                        activebackground="lightgreen")
btn_simular.pack(side="left", padx=10)
comp.ToolTip(btn_simular, "Simular (Ctrl+Q)")

btn_converter_txt_slider = tk.Button(frame_toolbar, text="🔁", bg="white", fg="purple",
                        font=font_button, state="disabled", command=converter_slider_txt,
                        activebackground="#7B68EE")
btn_converter_txt_slider.pack(side="left", padx=10)

# LabelFrame para os sliders dos servos
frame_servo = tk.LabelFrame(root, text="Controle dos Servos", borderwidth=3, font=font_labelFrame,
                            background="#03013D", fg="white", padx=10, pady=10)
frame_servo.pack(fill="both", expand=True, padx=20, pady=10)

frame_selecao_inicial = tk.Frame(frame_servo, bg="#03013D")
frame_selecao_inicial.pack(fill="both", expand=True)

frame_modo_texto = tk.Frame(frame_servo, bg="#03013D")

tk.Label(frame_modo_texto, text="Comandos: move(ID,ÂNGULO) e sleep(tempo)\nUma instrução por linha.", 
         font=("Arial", 10), bg="#03013D", fg="#50B3FA").pack(pady=5)

frame_editor = tk.Frame(frame_modo_texto, bg="#03013D")
frame_editor.pack(expand=True, fill="both", padx=20, pady=10)

linhas_num = tk.Text(frame_editor, width=2, padx=5, takefocus=0, border=0,
                     font=("Courier New", 12), bg="black", fg="white", state='disabled')
linhas_num.pack(side="left", fill="y")
linhas_num.tag_configure("right", justify='right')

campo_codigo = tk.Text(frame_editor, height=15, width=40, 
                       font=("Courier New", 12), bg="black", fg="#69FA57",
                       insertbackground="white", undo=True)
campo_codigo.pack(side="left", expand=True, fill="both")

# Vincula a função ao teclado para atualizar enquanto você digita
campo_codigo.bind("<KeyRelease>", lambda e:programa.atualizar_numeracao_linhas(campo_codigo, linhas_num))
scrollbar = tk.Scrollbar(frame_editor)
scrollbar.pack(side="right", fill="y")

# Usamos lambda para passar os widgets fixos
scrollbar.config(command=lambda *args: programa.sincronizar_scroll(linhas_num, campo_codigo, *args))

# Faz os widgets de texto avisarem a scrollbar quando rolarem (pelo mouse wheel)
linhas_num.config(yscrollcommand=scrollbar.set)
campo_codigo.config(yscrollcommand=scrollbar.set)

frame_modo_slider = tk.Frame(frame_servo, bg="#03013D")
frame_modo_slider.pack_propagate(False) # Impede que o frame mude de tamanho sozinho
frame_modo_slider.config(width=800, height=500)

frame_preview = tk.Frame(frame_modo_slider, bg="#03013D")
frame_preview.pack(side="right", fill="both", padx=20, pady=10)

tk.Label(frame_preview, text="Sequência Atual:", bg="#03013D", fg="white", font=("Arial", 10, "bold")).pack()

campo_preview = tk.Text(frame_preview, width=30, height=15, 
                        font=("Courier New", 12), bg="black", fg="#69FA57", # Verde estilo terminal
                        state='disabled')
campo_preview.pack(expand=True, fill="both")

servos = []
nomes = ["Tronco", "Ombro", "Cotovelo", "Punho \nVertical", "Punho \nRotacional", "Garra"]

for i,nome in enumerate(nomes):
  novo_servo = comp.Slider(frame_modo_slider, nome, i+1, 0, 180)
  servos.append(novo_servo)

# Chama a função uma vez ao abrir para já listar o que estiver conectado
atualizar_portas()

root.mainloop()