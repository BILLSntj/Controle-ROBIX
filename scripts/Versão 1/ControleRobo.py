import serial
import serial.tools.list_ports
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
from time import sleep
import threading
import os
import sys

serial_connection = None #Variável global para armazenar a conexão serial ativa

Sequencia_temporaria = {} #Dicionário para armazenar a sequência de passos temporariamente antes de salvar em um arquivo JSON
count_passos = 0 #Contador para numerar os passos na sequência
executando_loop = False #Flag para controlar a thread de execução do loop da sequência

font_button = ("Arial", 12, "bold") #Configuração de fonte para os botões da toolbar
font_labelFrame = ("Arial", 10, "bold") #Configuração de fonte para os LabelFrames
font_button_conexao = ("Arial", 10, "bold") #Configuração de fonte para o botão de conexão

id_slider = 0

class ToolTip:
    def __init__(self, widget, texto):
        self.widget = widget
        self.texto = texto
        self.tip_window = None
        # Vincula os eventos do mouse
        self.widget.bind("<Enter>", self.show_tip)
        self.widget.bind("<Leave>", self.hide_tip)

    def show_tip(self, event=None):
        if self.tip_window or not self.texto:
            return
        # Calcula a posição para a dica aparecer
        x, y, cx, cy = self.widget.bbox("insert")
        x = x + self.widget.winfo_rootx() + 25
        y = y + self.widget.winfo_rooty() + 20
        
        # Cria a janelinha (Toplevel) sem bordas do Windows
        self.tip_window = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True) # Remove botões de fechar/minimizar
        tw.wm_geometry(f"+{x}+{y}")
        
        label = tk.Label(tw, text=self.texto, justify='left',
                         background="#ffffe0", relief='solid', borderwidth=1,
                         font=("tahoma", "8", "normal"))
        label.pack(ipadx=1)

    def hide_tip(self, event=None):
        tw = self.tip_window
        self.tip_window = None
        if tw:
            tw.destroy()

# Classe para criar os sliders de controle dos servos (Nome, Slider e Botão de Enviar)
class Slider:
    def __init__(self, frame_servo, servo, id_servo, from_, to):
        self.id_servo = id_servo

        self.frame_slider = tk.Frame(frame_servo, background="#03013D")
        self.frame_slider.pack(side="left",expand=True, fill="both", padx=10, pady=10)
        self.label = tk.Label(self.frame_slider, text=servo, 
                              font= ("Arial", 11, "bold"),bg="#03013D", fg="white")
        self.label.pack(side="top", pady=(10,0))

        self.label_valor = tk.Label(self.frame_slider, text="90°", bg="#03013D", fg="white", font=("Arial", 12))
        self.label_valor.pack(side="top")

        self.img_button = tk.PhotoImage(file=recurso_caminho("img//seta_dupla_cima_2-Photoroom.png"))
        self.Button_low_speed = tk.Button(self.frame_slider,
                                bg="#0005FF", fg="white", image=self.img_button,
                                activebackground="#93BAFA", font=("Arial", 11),
                                width=25, height=25,anchor="center",
                                command=lambda: self.ajustar_valor(3))
        self.Button_low_speed.image = self.img_button # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector
        self.Button_low_speed.pack(side="top", anchor="center", pady=2)

        self.img_button_low = tk.PhotoImage(file=recurso_caminho("img//seta_cima_2-Photoroom.png"))  
        self.Button_low = tk.Button(self.frame_slider,
                                bg="#0005FF", fg="white", image=self.img_button_low,
                                activebackground="#93BAFA", font=("Arial", 11),
                                width=25, height=25,anchor="center",
                                command=lambda: self.ajustar_valor(1))
        self.Button_low.image = self.img_button_low # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector
        self.Button_low.pack(side="top", anchor="center", pady=2)

        self.slider = tk.Scale(
            self.frame_slider, 
            from_=from_, 
            to=to, 
            orient="vertical",
            showvalue=False,          # Esconde o valor padrão do slider
            length=150,             # Tamanho em pixels
            width=27,
            troughcolor="#50B3FA",    # Cor da trilha (cinza claro)
            bg="#040255",             # Cor do fundo do widget (mesma da janela)
            activebackground="#D6EEFF",
            highlightthickness=0,
            state="disabled"
        )
        self.slider.config(state="normal") # Habilita o slider para permitir a configuração do valor inicial
        self.slider.set(90) # Valor inicial
        self.slider.config(state="disabled") # Desabilita o slider para evitar que o usuário mova manualmente e perca a precisão do ajuste fino
        self.slider.pack(side="top", expand=True, fill="y")

        self.img_button_high = tk.PhotoImage(file=recurso_caminho("img//seta_baixo_2-Photoroom.png")) 
        self.Button_hight = tk.Button(self.frame_slider, image=self.img_button_high,
                                bg="#0005FF", fg="white", 
                                activebackground="#93BAFA", font=("Arial", 11),
                                width=25, height=25,anchor="center",
                                command=lambda: self.ajustar_valor(0))
        self.Button_hight.image = self.img_button_high # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector
        self.Button_hight.pack(side="top", anchor="center", pady=2)

        self.img_button_high_speed = tk.PhotoImage(file=recurso_caminho("img//seta_dupla_baixo_2-Photoroom.png"))
        self.Button_hight_speed = tk.Button(self.frame_slider, image=self.img_button_high_speed,
                                bg="#0005FF", fg="white", 
                                activebackground="#93BAFA", font=("Arial", 11),
                                width=25, height=25,anchor="center",
                                command=lambda: self.ajustar_valor(2))
        self.Button_hight_speed.image = self.img_button # Mantém uma referência para evitar que a imagem seja coletada pelo garbage collector
        self.Button_hight_speed.pack(side="top", anchor="center", pady=2)

    # Função para atualizar texto do valor do slider
    def atualizar_label_valor(self, valor):
        # Atualiza o texto numérico para você não perder a leitura do ângulo
        self.label_valor.config(text=f"{valor}°")
        enviar_comando_serial(self.id_servo, valor) # Envia o comando serial para o Arduino toda vez que o slider for movido, usando o id do servo e o valor atual do slider

    def ajustar_valor(self, valor):
        if valor == 0:
            novo_valor = self.slider.get() + 1
        elif valor == 1:
            novo_valor = self.slider.get() - 1
        elif valor == 2:
            novo_valor = self.slider.get() + 5
        else:
            novo_valor = self.slider.get() - 5
            
        if 0 <= novo_valor <= 180: # Verifica se o novo valor está dentro do intervalo permitido (0 a 180 graus)
            self.slider.config(state="normal") # Habilita o slider para permitir a atualização do valor
            self.slider.set(novo_valor) # Atualiza o valor do slider para o novo
            self.slider.config(state="disabled") # Desabilita o slider novamente para evitar que o usuário mova manualmente e perca a precisão do ajuste fino
            self.atualizar_label_valor(novo_valor) # Atualiza o texto do valor do slider e envia o comando serial para o Arduino com o novo valor


#Função para enviar o comando Serial para o Arduino, formatado em "id_servo:valor\n"
def enviar_comando_serial(id_servo, valor):
      if serial_connection and serial_connection.is_open: #Verifica se a conexão serial está ativa e aberta
        comando = f"{id_servo}:{valor}\n"  # Formato do comando
        serial_connection.write(comando.encode('utf-8'))  # Envia o comando para o Arduino

#Função para atualizar a lista de portas COM ativas no Windows
def atualizar_portas():
    portas = serial.tools.list_ports.comports()
    # Cria uma lista apenas com o nome da porta (ex: 'COM12')
    lista_portas = [p.device for p in portas]
    
    combo_portas['values'] = lista_portas
   
    if lista_portas:
        combo_portas.set(lista_portas[0]) # Seleciona a primeira encontrada
    else:
        combo_portas.set("") # Limpa se não houver nada

#Função para conectar ou desconectar da porta COM selecinada
def conectar_desconectar():
    global serial_connection
    if serial_connection is None: #Verifica se não há conexão ativa
        porta = combo_portas.get()
        if porta: #Verifica se há uma porta selecionada
            #Tenta estabelecer a conexão serial com a porta selecionada, usando baudrate 9600 e timeout de 1 segundo
            serial_connection = serial.Serial(porta, 9600, timeout=1)
            #Altera o texto e as cores do botão para indicar que está conectado
            btn_conectar.config(text="Desconectar", bg="#FF0000", fg="white", activebackground="#FFB8B8")
            #Exibe uma caixa de mensagem informando que a conexão foi estabelecida com sucesso
            messagebox.showinfo("Conexão", f"Conectado com sucesso em {porta}")
        else:
            #Exibe uma caixa de aviso informando que nenhuma porta foi selecionada ou está disponível
            messagebox.showwarning("Aviso", "Nenhuma porta selecionada ou disponível.")
    else:
        try:
            #Tenta fechar a conexão serial ativa
            if serial_connection and serial_connection.is_open:
                serial_connection.close()
            serial_connection = None
            #Altera o texto e as cores do botão para indicar que está desconectado
            btn_conectar.config(text="Conectar", fg="white", bg="#0005FF", activebackground="#93BAFA",)
            #Exibe uma caixa de mensagem informando que a desconexão foi realizada com sucesso
            messagebox.showinfo("Desconexão", "Desconectado com sucesso.")
        except Exception as e:
            messagebox.showerror("Erro", f"Erro ao desconectar: {str(e)}")

def adicionar_passo():
    #Lista com os servos
    servos = [servo1, servo2, servo3, servo4, servo5, servo6]

    #Valores atuais dos servos
    valores_servos = {}

    if serial_connection and serial_connection.is_open:
        global count_passos
        count_passos += 1 # Conta cada passo
        #Percorre a lista de servos e armazena os valores atuais em um dicionário
        for servo in servos:
            valores_servos[servo.id_servo] = servo.slider.get()

        #Grava a sequência em um dicionário temporário
        Sequencia_temporaria[f"Passo {count_passos}"] = valores_servos
    else:
        # Exibe uma caixa de aviso informando que não há conexão ativa para adicionar passos
        messagebox.showwarning("Aviso", "Nenhuma conexão ativa. Conecte-se a uma porta COM para adicionar passos.")
        return

# Função para salvar a sequência temporária em um arquivo JSON, com tratamento de erros e mensagens informativas para o usuário
def salvar_arquivo():
    global count_passos
    # Verifica se não tem alguma sequência temporária para evitar de criar um arquivo vazio
    if not Sequencia_temporaria: 
        messagebox.showwarning("Aviso", "Nenhuma sequência para salvar.")
        return
    
    # Abre uma caixa de diálogo para escolher o local e nome do arquivo JSON a ser salvo
    caminho_arquivo = filedialog.asksaveasfilename(defaultextension="json",
                                                   filetypes=[("arquivo JSON", "*.json")],
                                                   title="Salvar Sequência")
    
    # Verifica se o usuário cancelou a operação de salvar (caminho_arquivo vazio) e limpa a sequência temporária e o contador de passos
    if not caminho_arquivo:
        Sequencia_temporaria.clear()
        count_passos = 0
        return

    if caminho_arquivo: # Verifica se o caminho do arquivo é válido antes de tentar salvar
        try:
            # Salva o dicionário da sequência temporária em um arquivo JSON
            with open(caminho_arquivo, "w") as f:
                json.dump(Sequencia_temporaria, f, indent=4)
            count_passos = 0
            Sequencia_temporaria.clear()
            # Exibe uma caixa de mensagem informando que a sequência foi salva com sucesso no local escolhido
            messagebox.showinfo("Sucesso", f"Sequência salva com sucesso em '{caminho_arquivo}'.")
        except Exception as e:
            # Exibe uma caixa de erro informando que houve um problema ao salvar o arquivo 
            messagebox.showerror("Erro", f"Erro ao salvar arquivo: {str(e)}")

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
        
        if serial_connection and serial_connection.is_open:
            # Abre o arquivo JSON escolhido para leitura
            with open(caminho_arquivo, "r") as f:
                sequencia = json.load(f)
                for passo, valores in sequencia.items(): # Percorre cada passo da sequência e os valores dos servos correspondentes
                    for id_servo, valor in valores.items(): # Percorre cada servo e seu valor 
                        enviar_comando_serial(id_servo, valor) # Envia o comando serial
                        sleep(0.5)  # Pequena pausa entre os comandos para evitar sobrecarga
                    sleep(1)  # Pausa entre os passos    
        else:
            # Exibe uma caixa de aviso informando que não há conexão ativa para rodar a sequência do arquivo
            messagebox.showwarning("Aviso", "Nenhuma conexão ativa. Conecte-se a uma porta COM para rodar a sequência.")
    except Exception as e:
        # Exibe uma caixa de erro informando que houve um problema ao ler o arquivo ou enviar os comandos seriais
        messagebox.showerror("Erro", f"Erro ao ler arquivo: {str(e)}")
        return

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
                        enviar_comando_serial(id_servo, valor)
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

def deslocar_servo_direita():
    global id_slider

    id_slider += 1
    if id_slider > 6:
        id_slider = 1
    
    if id_slider == 1:
        servo1.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 2:
        servo2.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 3:
        servo3.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 4:
        servo4.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 5:
        servo5.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 6:
        servo6.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)

def deslocar_servo_esquerda():
    global id_slider

    id_slider -= 1
    if id_slider < 1:
        id_slider = 6
    
    if id_slider == 1:
        servo1.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 2:
        servo2.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 3:
        servo3.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 4:
        servo4.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 5:
        servo5.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo6.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
    elif id_slider == 6:
        servo6.frame_slider.config(borderwidth=2, relief="solid", highlightbackground="yellow", highlightcolor="yellow", highlightthickness=2)
        servo2.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo3.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo4.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo5.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)
        servo1.frame_slider.config(borderwidth=0, relief="flat", highlightthickness=0)

def subir_valor_slider():
    global id_slider

    if id_slider == 0:
        messagebox.showinfo("Seleção de Servo", "Use as setas esquerda/direita para selecionar um servo antes de ajustar o valor.")
        return
    elif id_slider == 1:
        servo1.slider.config(state="normal")
        servo1.slider.set(servo1.slider.get() - 1)
        servo1.slider.config(state="disabled")
        servo1.atualizar_label_valor(servo1.slider.get())
    elif id_slider == 2:
        servo2.slider.config(state="normal")
        servo2.slider.set(servo2.slider.get() - 1)
        servo2.slider.config(state="disabled")
        servo2.atualizar_label_valor(servo2.slider.get())
    elif id_slider == 3:
        servo3.slider.config(state="normal")
        servo3.slider.set(servo3.slider.get() - 1)
        servo3.slider.config(state="disabled")
        servo3.atualizar_label_valor(servo3.slider.get())
    elif id_slider == 4:
        servo4.slider.config(state="normal")
        servo4.slider.set(servo4.slider.get() - 1)
        servo4.slider.config(state="disabled")
        servo4.atualizar_label_valor(servo4.slider.get())
    elif id_slider == 5:
        servo5.slider.config(state="normal")
        servo5.slider.set(servo5.slider.get() - 1)
        servo5.slider.config(state="disabled")
        servo5.atualizar_label_valor(servo5.slider.get())
    elif id_slider == 6:
        servo6.slider.config(state="normal")
        servo6.slider.set(servo6.slider.get() - 1)
        servo6.slider.config(state="disabled")
        servo6.atualizar_label_valor(servo6.slider.get())

def descer_valor_slider():
    global id_slider

    if id_slider == 0:
        messagebox.showinfo("Seleção de Servo", "Use as setas esquerda/direita para selecionar um servo antes de ajustar o valor.")
        return
    elif id_slider == 1:
        servo1.slider.config(state="normal")
        servo1.slider.set(servo1.slider.get() + 1)
        servo1.slider.config(state="disabled")
        servo1.atualizar_label_valor(servo1.slider.get())
    elif id_slider == 2:
        servo2.slider.config(state="normal")
        servo2.slider.set(servo2.slider.get() + 1)
        servo2.slider.config(state="disabled")
        servo2.atualizar_label_valor(servo2.slider.get())
    elif id_slider == 3:
        servo3.slider.config(state="normal")
        servo3.slider.set(servo3.slider.get() + 1)
        servo3.slider.config(state="disabled")
        servo3.atualizar_label_valor(servo3.slider.get())
    elif id_slider == 4:
        servo4.slider.config(state="normal")
        servo4.slider.set(servo4.slider.get() + 1)
        servo4.slider.config(state="disabled")
        servo4.atualizar_label_valor(servo4.slider.get())
    elif id_slider == 5:
        servo5.slider.config(state="normal")
        servo5.slider.set(servo5.slider.get() + 1)
        servo5.slider.config(state="disabled")
        servo5.atualizar_label_valor(servo5.slider.get())
    elif id_slider == 6:
        servo6.slider.config(state="normal")
        servo6.slider.set(servo6.slider.get() + 1)
        servo6.slider.config(state="disabled")
        servo6.atualizar_label_valor(servo6.slider.get())

def tecla_pressionada(event):
    if event.keysym == "Right":
        deslocar_servo_direita()
    elif event.keysym == "Left":
        deslocar_servo_esquerda()
    elif event.keysym == "Up":
        subir_valor_slider()
    elif event.keysym == "Down":
        descer_valor_slider()
    elif event.keysym.upper() == "S" and (event.state & 0x0004):
        salvar_arquivo()
    elif event.keysym.upper() == "G":
        adicionar_passo()
    elif event.keysym.upper() == "R":
        rodar_arquivo()
    elif event.keysym.upper() == "L":
        loop_sequencia_thread()
    elif event.keysym.upper() == "P":
        parar_loop()

# Configuração da Janela
root = tk.Tk() # Cor de fundo clara para a janela principal
root.title("Controle ROBIX - Interface de Controle para Robô de 6 Servos")
root.configure(bg="#03013D")
root.bind("<Key>", tecla_pressionada) 
root.geometry("1280x750") # Tamanho da janela
try:
    caminho_logo = recurso_caminho("meu_logo.ico")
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

# LabelFrame para status de execução
frame_status = tk.LabelFrame(root, text="Status", borderwidth=0, font=font_labelFrame, fg="white",
                             relief="flat", background="#03013D",padx=10, pady=10)
frame_status.pack(padx=20, pady=10, fill="x")

# Label para mostrar o status atual (inicialmente preparado para gravar)
status_label = tk.Label(frame_status, text="Preparado para gravar!", 
                        bg="#03013D", fg="#69FA57", font=("Arial", 10, "bold"),
                        height=1)
status_label.pack(side="left", padx=5)

# LabelFrame para barra de tarefas
frame_toolbar = tk.LabelFrame(root, text="Toolbar", borderwidth=3, font=font_labelFrame, fg="white",
                              background="#03013D", padx=10, pady=10)
frame_toolbar.pack(padx=20, pady=10, fill="x")

# Botão de salvar
btn_salvar = tk.Button(frame_toolbar, text="💾", bg="white", fg="blue", 
                       font=font_button, command=salvar_arquivo, activebackground="lightblue")
btn_salvar.pack(side="left", padx=10)
ToolTip(btn_salvar, "Salvar sequência (Ctrl+S)") # Dica de ferramenta para o botão de salvar, indicando a função e o atalho de teclado correspondente

# Botão de gravar passo
btn_gravar = tk.Button(frame_toolbar, text="🔴", bg="white", fg="red",
                        font=font_button, command=adicionar_passo, activebackground="#FFA07A")
btn_gravar.pack(side="left", padx=10)
ToolTip(btn_gravar, "Gravar (G)")

# Botão de rodar arquivo
btn_rodar_arquivo = tk.Button(frame_toolbar, text="⌯⌲", width=2, bg="white", fg="purple", 
                              font=font_button, command=rodar_arquivo, activebackground="#CBC3E3")
btn_rodar_arquivo.pack(side="left", padx=10)
ToolTip(btn_rodar_arquivo, "Rodar arquivo (R)")

# Botão de loop da sequência
btn_loop = tk.Button(frame_toolbar, text="✓", bg="white", fg="green", 
                    font=font_button, command=loop_sequencia_thread, activebackground="lightgreen")
btn_loop.pack(side="left", padx=10)
ToolTip(btn_loop, "Iniciar loop (L)")

# Botão de parar o loop
btn_parar = tk.Button(frame_toolbar, text="✗", bg="white", fg="red", 
                                font=font_button, command=parar_loop, activebackground="#FF7F7F")
btn_parar.pack(side="left", padx=10)
ToolTip(btn_parar, "Parar loop (P)")

# LabelFrame para os sliders dos servos
frame_servo = tk.LabelFrame(root, text="Controle dos Servos", borderwidth=3, font=font_labelFrame,
                            background="#03013D", fg="white", padx=10, pady=10)
frame_servo.pack(fill="both", expand=True, padx=20, pady=10)
servo1 = Slider(frame_servo, "Tronco \n", 1, 0, 180)
servo2 = Slider(frame_servo, "Ombro \n", 2, 0, 180)
servo3 = Slider(frame_servo, "Cotovelo \n", 3, 0, 180)
servo4 = Slider(frame_servo, "Punho \n(Vertical)", 4, 0, 180)
servo5 = Slider(frame_servo, "Punho \n(Rotacional)", 5, 0, 180)
servo6 = Slider(frame_servo, "Garra \n", 6, 0, 180)

# Chama a função uma vez ao abrir para já listar o que estiver conectado
atualizar_portas()

root.mainloop()