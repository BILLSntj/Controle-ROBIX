import customtkinter as ctk
from customtkinter import CTkLabel, CTkButton, CTkFrame, CTkComboBox, CTkTabview, CTkTextbox, CTkScrollableFrame, CTkOptionMenu
from tkinter import messagebox
import comunicacao as com
import Componentes as comp
import manipulacao_arquivos as manarq
import navegar_servos as nav
import icones as icon
import ProgramacaoTXT as programa
import json
import time
from time import sleep
import threading
import os
import sys

# Global variables
serial_connection = None
executando_loop = False
executando_loop_txt = False
id_slider = 0
ultimo_tipo_aba = None

servos = []
nomes = ["Tronco", "Ombro", "Cotovelo", "Punho V", "Punho R", "Garra"]

# ========== Página Configurações ==========
# Fonte
font_button = ("Arial", 12, "bold")
font_labelFrame = ("Arial", 10, "bold")
font_button_conexao = ("Arial", 10, "bold")

# Status
Status_sem_aba = ""
Status_script = "Modo: Script"
Status_slider = "Modo: Instrução Manual"
Status_loop_slider = "Executando Loop da Instrução"
Status_loop_script = "Executando Loop do Script"

# Cores
cor_fundo = "#020817"
cor_texto = "white"
cor_texto_botoes = "black"
cor_botoes = "#00f0ff"
cor_botoes_conexao = "#3b82f6"

BUTTON_WIDTH = 25
BUTTON_HEIGHT = 25
ICON_SIZE = 25

# ========== Funções ==========

def atualizar_portas():
    lista_portas = com.listar_portas()
    combo_portas.configure(values=lista_portas)
    
    if lista_portas:
        combo_portas.set(lista_portas[0])
    else:
        combo_portas.set("")

def conectar_desconectar():
    if com.serial_connection is None:
        porta = combo_portas.get()
        
        if porta:
            if com.abrir_conexao(porta):
                com.iniciar_verificacao(alerta_desconexao)
                btn_conectar.configure(text="Desconectar")
                combo_portas.configure(state="disabled")
                messagebox.showinfo("Conexão", f"Conectado com sucesso em {porta}")
            else:
                messagebox.showerror("Erro", "Não foi possível abrir a porta serial.")
        else:
            messagebox.showwarning("Aviso", "Nenhuma porta selecionada ou disponível.")
    else:
        if com.fechar_conexao():
            btn_conectar.configure(text="Conectar")
            combo_portas.configure(state="normal")
            messagebox.showinfo("Desconexão", "Desconectado com sucesso.")
        else:
            messagebox.showerror("Erro", "Falha ao encerrar a conexão.")

def alerta_desconexao():
    messagebox(title="Erro de Hardware", message="A conexão com o Arduino foi perdida!")
    btn_conectar.configure(text="Conectar")

def adicionar_passo():
    id_aba_selecionada = tabControl.get()
    
    if not id_aba_selecionada:
        messagebox(title="Aviso", message="Selecione a aba manual para fazer a gravação.")
        return

    dados = abas_controle.get(id_aba_selecionada)

    if dados and dados["tipo"] == "slider":
        servos_lista = dados["servos"]
        preview_widget = dados["preview"]
        
        resultado = manarq.adicionar_passo(servos_lista)
        disparar_gravacao_log()
        btn_converter_txt_slider.configure(state="normal")
        
        if resultado:
            messagebox(title=resultado[0], message=resultado[1])
    else:
        messagebox(title="Aviso", message="A aba atual não permite gravação (mude para o modo Manual).")

def formata_dados_log(widget_alvo, valores_servos):
    try:
        widget_alvo.configure(state="normal")

        for id_servo, angulo in valores_servos.items():
            comando_texto = f"move({id_servo},{angulo})\n"
            widget_alvo.insert(ctk.END, comando_texto)
            widget_alvo.insert(ctk.END, "sleep(1.0)\n")
        
        widget_alvo.see(ctk.END)
        widget_alvo.configure(state="disabled")

    except Exception as e:
        print(f"Erro ao atualizar log da aba: {e}")

def escrever_preview(widget_alvo, comando_texto):
    widget_alvo.configure(state="normal")
    widget_alvo.insert(ctk.END, comando_texto)
    widget_alvo.see(ctk.END)
    widget_alvo.configure(state="disabled")

def disparar_gravacao_log():
    id_aba_selecionada = tabControl.get()
    
    if not id_aba_selecionada:
        return
    
    dados = abas_controle.get(id_aba_selecionada)
    
    if dados and dados["tipo"] == "slider":
        widget_alvo = dados["preview"]
        
        try:
            passo_nome = list(manarq.Sequencia_temporaria.keys())[-1]
            valores = manarq.Sequencia_temporaria[passo_nome]
            
            t = threading.Thread(target=formata_dados_log, args=(widget_alvo, valores), daemon=True)
            t.start()
        except IndexError:
            print("Nenhuma sequência temporária encontrada para gravar no log.")
    else:
        print("Aba atual não possui campo de preview (não é modo slider).")

def converter_slider_txt():
    id_aba_selecionada = tabControl.get()
    
    if not id_aba_selecionada:
        messagebox(title="Conversão", message="Selecione uma aba de 'Instrução Manual' para converter.")
        return
    
    dados_origem = abas_controle.get(id_aba_selecionada)

    if not dados_origem or dados_origem["tipo"] != "slider":
        messagebox(title="Conversão", message="Selecione uma aba de 'Instrução Manual' para converter.")
        return

    linhas_log = dados_origem["preview"].get("1.0", ctk.END).splitlines()
    linhas_limpas = [l for l in linhas_log if l.strip() and not l.startswith("---")]
    conteudo_final = "\n".join(linhas_limpas)

    if not conteudo_final.strip():
        messagebox(title="Conversão", message="O log está vazio. Grave alguns passos antes de converter.")
        return

    adicionar_aba("texto")
    id_aba_destino = tabControl.get()
    dados_destino = abas_controle.get(id_aba_destino)
    
    widget_codigo = dados_destino["codigo"]
    widget_linhas = dados_destino["linha_num"]
    
    widget_codigo.delete("1.0", ctk.END)
    widget_codigo.insert("1.0", conteudo_final)
    
    programa.atualizar_numeracao_linhas(widget_codigo, widget_linhas)
    messagebox(title="Conversão", message="Sequência convertida com sucesso em uma nova aba!")

def salvar_arquivo():
    id_aba_selecionada = tabControl.get()
    
    if not id_aba_selecionada:
        messagebox(title="Aviso", message="Não há nenhuma aba aberta para salvar.")
        return

    dados = abas_controle.get(id_aba_selecionada)

    if not dados:
        messagebox(title="Aviso", message="Não há nenhuma aba aberta para salvar.")
        return

    if dados["tipo"] == "slider":
        tipo_arquivo = "json"
        widget_alvo = dados["preview"]
    else:
        tipo_arquivo = "txt"
        widget_alvo = dados["codigo"]

    resultado = manarq.salvar_arquivo(tipo_arquivo, widget_alvo)

    if resultado:
        tipo_status = resultado[0]
        mensagem = resultado[1]

        if tipo_status == "Erro":
            messagebox(title=tipo_status, message=mensagem)
        elif tipo_status == "Aviso":
            messagebox(title=tipo_status, message=mensagem)
        elif tipo_status == "Sucesso":
            if dados["tipo"] == "slider":
                btn_converter_txt_slider.configure(state="disabled")
            messagebox(title=tipo_status, message=mensagem)

def rodar_arquivo():
    resultado = manarq.rodar_arquivo()

    if resultado:
        tipo = resultado[0]
        message = resultado[1]

        if tipo == "Erro":
            messagebox(title=tipo, message=message)
        elif tipo == "Aviso":
            messagebox(title=tipo, message=message)

def exibir_abrir_arquivo():
    adicionar_aba("texto")
    id_aba_atual = tabControl.get()
    dados = abas_controle.get(id_aba_atual)
    
    widget_codigo = dados["codigo"]
    widget_linhas = dados["linha_num"]

    resultado = manarq.abrir_arquivo_txt(widget_codigo, widget_linhas)

    if resultado:
        tipo = resultado[0]
        message = resultado[1]

        if tipo == "Erro":
            messagebox(title=tipo, message=message)
            tabControl.delete(id_aba_atual)
            del abas_controle[id_aba_atual]
        elif tipo == "Sucesso":
            tabControl.tab(id_aba_atual, text=f"{manarq.nome_arquivo} ")
            status_label.configure(text="Modo: Editor de Texto")
            messagebox(title=tipo, message=message)

def acao_compilar():
    id_aba = tabControl.get()
    
    if not id_aba:
        messagebox(title="Aviso", message="Nenhuma aba selecionada.")
        return
    
    txt_widget = abas_controle[id_aba]["codigo"]
    conteudo = txt_widget.get("1.0", ctk.END)

    tokens = programa.lexer(conteudo)
    instrucao, status = programa.parser(tokens)

    if status == "Sucesso":
        messagebox(title="Compilador ROBIX", message="Sucesso: Código pronto para execução!")
    else:
        messagebox(title="Erro de Compilação", message=status)

def loop_sequencia_txt_thread():
    global executando_loop_txt
    if not executando_loop_txt:
        id_aba_string = tabControl.get()
        
        if not id_aba_string:
            messagebox(title="Aviso", message="Selecione uma aba para executar.")
            return
        
        dados = abas_controle.get(id_aba_string)

        if dados and dados["tipo"] == "texto":
            conteudo = dados["codigo"].get("1.0", ctk.END)
            tokens = programa.lexer(conteudo)
            instrucoes, status = programa.parser(tokens)
            if status == "Sucesso":
                executando_loop_txt = True
                status_label.configure(text=Status_loop_script)
                configurar_botoes_interface("disabled")
                
                thread = threading.Thread(target=loop_sequencia_txt, args=(instrucoes,), daemon=True)
                thread.start()
            else:
                messagebox(title="Erro de sintaxe", message=status)
        else:
            messagebox(title="Aviso", message="Selecione uma aba de Editor de Texto para o loop.")
    else:
        messagebox(title="Loop", message="A sequência já está em execução.")

def loop_sequencia_txt(lista_instrucoes):
    global executando_loop_txt
    try:
        while executando_loop_txt:
            if com.serial_connection and com.serial_connection.is_open:
                executar_instrucoes(lista_instrucoes)
                sleep(1)
            else:
                executando_loop_txt = False
                root.after(0, lambda: messagebox(title="Aviso", message="Conexão serial perdida."))
                break
    except Exception as e:
        print(f"Erro no loop: {e}")
    finally:
        executando_loop_txt = False
        root.after(0, lambda: configurar_botoes_interface("normal"))
        id_aba = tabControl.get()
        if id_aba:
            dados = abas_controle.get(id_aba)
            if dados:
                if dados["tipo"] == "texto":
                    status_label.configure(text=Status_script)
                elif dados["tipo"] == "slider":
                    status_label.configure(text=Status_slider)
            else:
                status_label.configure(text="")

def executar_instrucoes(lista_instrucoes):
    global executando_loop_txt

    def rodar_lista(lista):
        for cmd in lista:
            if not executando_loop_txt:
                break
            
            if cmd["tipo"] == "MOVE":
                com.enviar_comando_serial(cmd["servo"], cmd["posicao"])
            
            elif cmd["tipo"] == "CALL":
                nome = cmd["metodo"]
                if nome in programa["metodos"]:
                    rodar_lista(programa["metodos"][nome])
                else:
                    print(f"Erro: Método {nome} não definido.")

    rodar_lista(programa["principal"])

def configurar_botoes_interface(estado):
    botoes = [btn_salvar, btn_gravar, btn_rodar_arquivo, btn_abrir, menu_novo, btn_simular, btn_loop, btn_loop_txt]
    for b in botoes:
        b.configure(state=estado)

def loop_sequencia_thread():
    global executando_loop
    if not executando_loop:
        executando_loop = True
        status_label.configure(text=Status_loop_slider)
        thread = threading.Thread(target=loop_sequencia, daemon=True)
        thread.start()
    else:
        messagebox(title="Loop", message="A sequência já está em execução.")

def loop_sequencia():
    global executando_loop
    try:
        from tkinter import filedialog
        caminho_arquivo = filedialog.askopenfilename(
            defaultextension="json",
            filetypes=[("arquivo JSON", "*.json")],
            title="Abrir Sequência para Loop"
        )
        
        if not caminho_arquivo:
            executando_loop = False
            return

        with open(caminho_arquivo, "r") as f:
            sequencia = json.load(f)

        root.after(0, lambda: configurar_interface_operacao("disabled"))

        while executando_loop:
            if com.serial_connection and com.serial_connection.is_open:
                
                for passo, valores in sequencia.items():
                    if not executando_loop:
                        break
                    
                    for id_servo, valor in valores.items():
                        if not executando_loop:
                            break
                        
                        com.enviar_comando_serial(id_servo, valor)
                        sleep(0.1)
                    
                    sleep(0.5)
                
                sleep(1)
            else:
                root.after(0, lambda: messagebox(title="Aviso", message="Conexão serial perdida."))
                break

    except Exception as e:
        root.after(0, lambda: messagebox(title="Erro", message=f"Erro no processamento JSON: {str(e)}"))
    
    finally:
        executando_loop = False
        root.after(0, lambda: configurar_interface_operacao("normal"))
        id_aba = tabControl.get()
        if id_aba:
            dados = abas_controle.get(id_aba)
            if dados:
                if dados["tipo"] == "texto":
                    status_label.configure(text=Status_script)
                elif dados["tipo"] == "slider":
                    status_label.configure(text=Status_slider)
            else:
                status_label.configure(text="")

def configurar_interface_operacao(estado):
    botoes = [btn_salvar, btn_gravar, btn_rodar_arquivo, btn_loop, 
              btn_abrir, menu_novo, btn_simular, btn_converter_txt_slider, btn_loop_txt]
    
    for b in botoes:
        try:
            b.configure(state=estado)
        except:
            pass

def parar_loop():
    global executando_loop, executando_loop_txt
    
    if executando_loop or executando_loop_txt:
        executando_loop = False
        executando_loop_txt = False
        root.after(0, lambda: configurar_interface_operacao("normal"))
        messagebox(title="Loop", message="A sequência em loop foi parada.")
    else:
        messagebox(title="Loop", message="Nenhuma sequência em loop está em execução.")

def recurso_caminho(relativo):
    try:
        base = sys._MEIPASS
    except Exception:
        base = os.path.abspath(".")
    return os.path.join(base, relativo)

def exibir_mudanca_slider(tipo_mudanca):
    id_aba = tabControl.get()
    
    if not id_aba:
        return
    
    if tipo_mudanca == "Up":
        resultado = nav.subir_valor_slider(id_aba, abas_controle)
        if resultado:
            messagebox(title=resultado[0], message=resultado[1])
    elif tipo_mudanca == "Down":
        resultado = nav.descer_valor_slider(id_aba, abas_controle)
        if resultado:
            messagebox(title=resultado[0], message=resultado[1])

def tecla_pressionada(event):
    id_aba = tabControl.get()
    
    if not id_aba:
        return
    
    dados = abas_controle.get(id_aba)
    if not dados:
        return
    
    if event.keysym == "Right" and dados["tipo"] == "slider":
        nav.deslocar_servo_direita(id_aba, abas_controle)
    elif event.keysym == "Left" and dados["tipo"] == "slider":
        nav.deslocar_servo_esquerda(id_aba, abas_controle)
    elif event.keysym == "Up" and dados["tipo"] == "slider":
        exibir_mudanca_slider(event.keysym)
    elif event.keysym == "Down" and dados["tipo"] == "slider":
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

def executar_script():
    id_aba = tabControl.get()
    
    if not id_aba:
        messagebox(title="Aviso", message="Nenhuma aba selecionada.")
        return
    
    dados = abas_controle.get(id_aba)
    
    if dados and dados["tipo"] == "texto":
        conteudo = dados["codigo"].get("1.0", ctk.END)
        tokens = programa.lexer(conteudo)
        instrucoes, status = programa.parser(tokens)
        
        if status == "Sucesso":
            threading.Thread(target=simular, args=(instrucoes,), daemon=True).start()
            status_label.configure(text="Executando")
        else:
            status_label.configure(text="Modo: script")
            messagebox(title="Erro de Sintaxe", message=status)
    else:
        messagebox(title="Aviso", message="Selecione uma aba de Editor de Texto para executar o script.")

def simular(lista_instrucoes):
    programa.executar_instrucoes(lista_instrucoes)

def criar_aba_novo(escolha):
    if escolha == "🎮 Instrução Manual (Sliders)":
        adicionar_aba("slider")
    elif escolha == "⌨ Entrada por Texto":
        adicionar_aba("texto")
    # Reseta o menu para a opção padrão
    menu_novo.set("Novo")

def adicionar_aba(tipo):
    """
    ZERO FLICKER: Cria frame vazio, monta depois em background
    """
    global ultimo_tipo_aba
    
    tab_id = str(len(abas_controle) + 1)
    titulo = f"new instruction {tab_id} " if tipo == "slider" else f"new script {tab_id} "
    
    # 1. CRIA ABA VAZIA
    aba_frame = tabControl.add(titulo)
    aba_frame.configure(fg_color=cor_fundo)
    
    # 2. ATIVA IMEDIATAMENTE (sem conteúdo ainda)
    tabControl.set(titulo)
    ultimo_tipo_aba = tipo
    
    # 3. MONTA CONTEÚDO EM BACKGROUND (200ms depois, quando já renderizou)
    root.after(200, lambda: montar_conteudo_aba(aba_frame, titulo, tipo))
    
    # 4. ATUALIZA BOTÕES
    root.after(210, lambda: configurar_botoes_por_tipo(tipo))

def montar_conteudo_aba(aba_frame, titulo, tipo):
    """Monta conteúdo depois que a aba já está visível"""
    if tipo == "slider":
        _criar_aba_slider(aba_frame, titulo)
    else:
        _criar_aba_texto(aba_frame, titulo)

def _criar_aba_slider(aba_frame, titulo):
    """Cria slider em background"""
    f_slider = CTkFrame(aba_frame, fg_color=cor_fundo)
    f_slider.pack(fill="both", expand=True, padx=10, pady=10)

    servos_aba = []
    for i, nome in enumerate(nomes):
        novo_servo = comp.Slider(f_slider, nome, i+1, 0, 180)
        servos_aba.append(novo_servo)

    f_preview = CTkFrame(f_slider, fg_color=cor_fundo)
    f_preview.pack(side="right", fill="both", padx=20, pady=10)
    
    CTkLabel(f_preview, text="Sequência Atual:", text_color="white", 
            fg_color=cor_fundo, font=("Arial", 10)).pack()
    
    txt_preview = CTkTextbox(f_preview, width=300, height=400, state="disabled",
                            text_color="#69FA57", fg_color="#1a1a1a")
    txt_preview.pack(expand=True, fill="both")
    
    abas_controle[titulo] = {
        "tipo": "slider", 
        "servos": servos_aba, 
        "preview": txt_preview, 
        "id_slider": 0
    }

def _criar_aba_texto(aba_frame, titulo):
    """Cria texto em background"""
    f_editor = CTkFrame(aba_frame, fg_color=cor_fundo)
    f_editor.pack(expand=True, fill="both", padx=20, pady=10)

    linhas_num = CTkTextbox(f_editor, width=50, state="disabled", 
                           text_color="#69FA57", fg_color="#1a1a1a")
    linhas_num.pack(side="left", fill="y")

    txt_codigo = CTkTextbox(f_editor, height=400, width=500, 
                           text_color="#69FA57", fg_color="#1a1a1a")
    txt_codigo.pack(side="left", expand=True, fill="both")
    txt_codigo.bind("<KeyRelease>", lambda e: programa.atualizar_numeracao_linhas(txt_codigo, linhas_num))
    
    abas_controle[titulo] = {
        "tipo": "texto", 
        "codigo": txt_codigo, 
        "linha_num": linhas_num
    }
    
        
def ao_mudar_aba():
    global ultimo_tipo_aba
    id_aba = tabControl.get()
    
    if not id_aba:
        if status_label.cget("text") != "":
            status_label.configure(text="", require_redraw=False)
        return
    
    dados = abas_controle.get(id_aba)
    if not dados: return

    tipo_atual = dados["tipo"]

    if tipo_atual != ultimo_tipo_aba:
        ultimo_tipo_aba = tipo_atual
        
        novo_status = Status_script if tipo_atual == "texto" else Status_slider
        if status_label.cget("text") != novo_status:
            status_label.configure(text=novo_status, require_redraw=False)
            
        # Agendamos para depois que a aba terminar de renderizar
        root.after_idle(lambda: configurar_botoes_por_tipo(tipo_atual))

def configurar_botoes_por_tipo(tipo):
    """
    Atualiza os estados da Toolbar sem causar flicker usando require_redraw=False
    """
    if tipo == "texto":
        config = [
            (btn_gravar, "disabled"), (btn_rodar_arquivo, "disabled"),
            (btn_loop, "disabled"), (btn_converter_txt_slider, "disabled"),
            (btn_abrir, "normal"), (btn_loop_txt, "normal"), (btn_simular, "normal"),
            (btn_salvar, "normal"), (btn_compilar, "normal")
        ]
    else:
        config = [
            (btn_gravar, "normal"), (btn_rodar_arquivo, "normal"),
            (btn_loop, "normal"), (btn_converter_txt_slider, "normal"), 
            (btn_loop_txt, "disabled"), (btn_simular, "disabled"),
            (btn_salvar, "normal"), (btn_compilar, "disabled")
        ]

    for botao, estado in config:
        try:
            if botao.cget("state") != estado:
                # Mudança lógica sem aviso imediato ao motor gráfico
                botao.configure(state=estado, require_redraw=False)
        except:
            continue
    
    # Única chamada de atualização para a janela toda
    root.update_idletasks()

# ========== Configuração da Janela ==========
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

root = ctk.CTk()
root.attributes("-alpha", 0.99)
root.tk.call('tk', 'scaling', 1.0)
root.title("Controle ROBIX - Interface de Controle para Robô de 6 Servos")
root.geometry("1280x750")
root.configure(fg_color=cor_fundo)

try:
    caminho_logo = recurso_caminho("img/meu_logo.ico")
    root.iconbitmap(caminho_logo)
except Exception as e:
    print(f"Erro ao carregar logo: {e}")

imgs = icon.carregar_icones()

# Frame de Conexão
frame_conexao = CTkFrame(root, fg_color=cor_fundo)
frame_conexao.pack(padx=10, pady=10, fill="x")

CTkLabel(frame_conexao, text="Porta Serial:", font=font_labelFrame, fg_color=cor_fundo, text_color="white").pack(side="left", padx=5)

combo_portas = CTkComboBox(frame_conexao, width=150)
combo_portas.pack(side="left", padx=5)

btn_conectar = CTkButton(frame_conexao, text="Conectar", command=conectar_desconectar, 
                         font=font_button_conexao, width=100)
btn_conectar.pack(side="left", padx=5)

btn_refresh = CTkButton(frame_conexao, text="⭯", command=atualizar_portas, width=50)
btn_refresh.pack(side="left", padx=5)

status_label = CTkLabel(frame_conexao, text=Status_sem_aba, font=("Arial", 10),fg_color=cor_fundo, 
                        text_color="white")
status_label.pack(side="right", padx=20)

# Frame Toolbar
frame_toolbar = CTkFrame(root, 
                        fg_color=cor_fundo,
                        border_color="#808080",      # Cinza escuro
                        border_width=1,              # Largura da borda
                        corner_radius=8,
                        height=60)             # Cantos 
frame_toolbar.pack(padx=20, pady=10, fill="x")
frame_toolbar.pack_propagate(False)

for i in range(11):
    frame_toolbar.grid_columnconfigure(i, weight=0, minsize=BUTTON_WIDTH + 10)
frame_toolbar.grid_rowconfigure(0, minsize=BUTTON_HEIGHT + 10)

menu_novo = CTkOptionMenu(frame_toolbar, 
                          values=["🎮 Instrução Manual (Sliders)", "⌨ Entrada por Texto"],
                          command=criar_aba_novo,
                          width=BUTTON_WIDTH, 
                          height=BUTTON_HEIGHT,
                          fg_color=cor_botoes,
                          button_color=cor_botoes,
                          text_color=cor_texto_botoes)
menu_novo.set("Novo")  # Texto padrão exibido
menu_novo.grid(row=0, column=0, padx=5, pady=5)

def criar_botao(texto, coluna, comando):
    btn = CTkButton(frame_toolbar, text=texto, command=comando, 
                   width=80, height=BUTTON_HEIGHT, fg_color=cor_botoes, text_color=cor_texto_botoes)
    btn.grid(row=0, column=coluna, padx=5, pady=15)
    return btn

btn_salvar = criar_botao("Salvar", 1, salvar_arquivo)
btn_abrir = criar_botao("Abrir", 2, exibir_abrir_arquivo)
btn_compilar = criar_botao("Compilar", 3, acao_compilar)
btn_simular = criar_botao("Simular", 4, executar_script)
btn_loop_txt = criar_botao("Loop Txt", 5, loop_sequencia_txt_thread)
btn_gravar = criar_botao("Gravar", 6, adicionar_passo)
btn_converter_txt_slider = criar_botao("Converter", 7, converter_slider_txt)
btn_rodar_arquivo = criar_botao("Rodar", 8, rodar_arquivo)
btn_loop = criar_botao("Play", 9, loop_sequencia_thread)
btn_parar = criar_botao("Stop", 10, parar_loop)

# Frame de Abas
frame_servo = CTkFrame(root, fg_color="transparent")
frame_servo.pack(fill="both", expand=True, padx=20, pady=5)

tabControl = CTkTabview(frame_servo, fg_color=cor_fundo, 
                        bg_color=cor_fundo, 
                        border_color="#808080",      # Cinza escuro
                        border_width=1,              # Largura da borda
                        corner_radius=8,
                        command=ao_mudar_aba)
tabControl.pack(fill="both", expand=True)

abas_controle = {}

atualizar_portas()


root.bind("<Key>", tecla_pressionada)
root.mainloop()