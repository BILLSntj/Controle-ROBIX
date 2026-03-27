import comunicacao as com
import Componentes as comp
import manipulacao_arquivos as manarq
import navegar_servos as nav
import icones as icon
import ProgramacaoTXT as programa
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import json
import time
from time import sleep
import threading
import os
import sys

serial_connection = None #Variável global para armazenar a conexão serial ativa

executando_loop = False #Flag para controlar a thread de execução do loop da sequência
executando_loop_txt = False

id_slider = 0

servos = []
nomes = ["Tronco", "Ombro", "Cotovelo", "Punho V", "Punho R", "Garra"]

# ---------- Configuração da pagina ----------
# Fontes de texto
font_button = ("Arial", 12, "bold") #Configuração de fonte para os botões da toolbar
font_labelFrame = ("Arial", 10, "bold") #Configuração de fonte para os LabelFrames
font_button_conexao = ("Arial", 10, "bold") #Configuração de fonte para o botão de conexão
# Texto do Status
Status_sem_aba = ""
Status_script = "Modo: Script"
Status_slider = "Modo: Instrução Manual"
Status_loop_slider = "Executando Loop da Instrulção"
Status_loop_script = "Executando Loop do Script"
# Cores da página
cor_fundo = "#020817"
cor_texto = "white"
cor_botoes_conexao = "#3b82f6"
cor_botoes = "#00f0ff"
cor_aba = "#CACAC5"
cor_aba_selecionada = "#ABABA6"
cor_botoes_toolbar = "black"
# -------------------------------------------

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
                btn_conectar.config(text="Desconectar", bg=cor_botoes_conexao, fg=cor_texto, activebackground="#FFB8B8")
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
            btn_conectar.config(text="Conectar", fg=cor_texto, bg=cor_botoes_conexao, activebackground="#93BAFA")
            combo_portas.config(state="normal")
            messagebox.showinfo("Desconexão", "Desconectado com sucesso.")
        else:
            messagebox.showerror("Erro", "Falha ao encerrar a conexão.")

def alerta_desconexao():
    messagebox.showwarning("Erro de Hardware", "A conexão com o Arduino foi perdida!")

    btn_conectar.config(text="Conectar", fg=cor_texto, bg="#0005FF", activebackground="#93BAFA")

def adicionar_passo():
    # 1. Identifica a aba selecionada (retorna o ID da aba como string)
    id_aba_selecionada = tabControl.select()
    
    if not id_aba_selecionada:
        messagebox.showwarning("Aviso", "Selecione a aba manual para fazer a gravação.")
        return

    # 2. Busca os dados no dicionário usando a string do ID diretamente
    # Certifique-se de que ao criar a aba, você usou dict_abas[str(nova_tab)]
    dados = abas_controle.get(root.nametowidget(id_aba_selecionada))

    if dados and dados["tipo"] == "slider":
        servos_lista = dados["servos"]
        preview_widget = dados["preview"]
        
        # 3. Executa a lógica de gravação no arquivo JSON (manarq)
        resultado = manarq.adicionar_passo(servos_lista)
        
        # 4. Dispara o log passando o widget de preview desta aba
        # Note: aqui chamamos a função que você já tem, ajustada para abas
        disparar_gravacao_log() 
        
        # Habilita o botão de converter, já que agora temos algo no log
        btn_converter_txt_slider.config(state="normal")
        
        if resultado:
             messagebox.showwarning(resultado[0], resultado[1])
    else:
        messagebox.showwarning("Aviso", "A aba atual não permite gravação (mude para o modo Manual).")

def formata_dados_log(widget_alvo, valores_servos):
    try:
        # Habilita o widget para escrita
        widget_alvo.config(state="normal")

        for id_servo, angulo in valores_servos.items():
            comando_texto = f"move({id_servo},{angulo})\n"
            widget_alvo.insert(tk.END, comando_texto)
            widget_alvo.insert(tk.END, "sleep(1.0)\n")
        
        # Faz o scroll automático para o final e bloqueia edição
        widget_alvo.see(tk.END)
        widget_alvo.config(state="disabled")

    except Exception as e:
        print(f"Erro ao atualizar log da aba: {e}")

def escrever_preview(widget_alvo, comando_texto):
    # Agora ela recebe 'widget_alvo', que é o campo_preview da aba ativa
    widget_alvo.config(state="normal")   
    widget_alvo.insert(tk.END, comando_texto)
    widget_alvo.see(tk.END)
    widget_alvo.config(state="disabled")

def disparar_gravacao_log():
    # 1. Identifica a aba selecionada no momento
    aba_atual_id = root.nametowidget(tabControl.select())
    dados = abas_controle.get(aba_atual_id)
    
    # 2. Verifica se a aba atual é do tipo slider (que tem o preview)
    if dados and dados["tipo"] == "slider":
        widget_alvo = dados["preview"] # Pegamos o Text widget da aba ativa
        
        # 3. Pega os últimos valores gravados no manarq
        try:
            passo_nome = list(manarq.Sequencia_temporaria.keys())[-1]
            valores = manarq.Sequencia_temporaria[passo_nome]
            
            # 4. Inicia a thread passando o widget_alvo específico desta aba
            # Note que mudei o nome da função alvo para 'formata_dados_log' conforme seu padrão
            t = threading.Thread(target=formata_dados_log, args=(widget_alvo, valores), daemon=True)
            t.start()
        except IndexError:
            # Caso a lista de sequências esteja vazia
            print("Nenhuma sequência temporária encontrada para gravar no log.")
    else:
        print("Aba atual não possui campo de preview (não é modo slider).")

def converter_slider_txt():
    # 1. Identifica a aba de slider que o usuário quer converter
    aba_origem_id = root.nametowidget(tabControl.select())
    dados_origem = abas_controle.get(aba_origem_id)

    # Segurança: verifica se o usuário está mesmo em uma aba de slider
    if not dados_origem or dados_origem["tipo"] != "slider":
        messagebox.showwarning("Conversão", "Selecione uma aba de 'Instrução Manual' para converter.")
        return

    # 2. Pega o conteúdo do log lateral (campo_preview) daquela aba
    # Filtramos as linhas de "--- Passo X ---" para o código ir limpo
    linhas_log = dados_origem["preview"].get("1.0", tk.END).splitlines()
    linhas_limpas = [l for l in linhas_log if l.strip() and not l.startswith("---")]
    conteudo_final = "\n".join(linhas_limpas)

    if not conteudo_final.strip():
        messagebox.showwarning("Conversão", "O log está vazio. Grave alguns passos antes de converter.")
        return

    # 3. Cria uma nova aba de texto
    adicionar_aba("texto")
    
    # 4. Pega os dados da aba de texto recém-criada (que agora é a ativa)
    aba_destino_id = root.nametowidget(tabControl.select())
    dados_destino = abas_controle.get(aba_destino_id)
    
    # 5. Insere o código e atualiza a numeração
    widget_codigo = dados_destino["codigo"]
    widget_linhas = dados_destino["linha_num"]
    
    widget_codigo.delete("1.0", tk.END)
    widget_codigo.insert("1.0", conteudo_final)
    
    # Atualiza a numeração de linhas da nova aba
    programa.atualizar_numeracao_linhas(widget_codigo, widget_linhas)

    messagebox.showinfo("Conversão", "Sequência convertida com sucesso em uma nova aba!")

# Função para salvar a sequência temporária em um arquivo JSON, com tratamento de erros e mensagens informativas para o usuário
def salvar_arquivo():
    # 1. Identifica qual aba o usuário está vendo agora
    aba_atual_id = root.nametowidget(tabControl.select())
    dados = abas_controle.get(aba_atual_id)

    if not dados:
        messagebox.showwarning("Aviso", "Não há nenhuma aba aberta para salvar.")
        return

    # 2. Decide o tipo de salvamento com base no tipo da aba ativa
    if dados["tipo"] == "slider":
        tipo_arquivo = "json"
        # Para abas de slider, o manarq geralmente salva a 'Sequencia_temporaria'
        # Mas passamos o widget de preview caso sua função manarq precise dele
        widget_alvo = dados["preview"]
    else:
        tipo_arquivo = "txt"
        widget_alvo = dados["codigo"]

    # 3. Chama a função de salvamento do seu módulo manarq
    resultado = manarq.salvar_arquivo(tipo_arquivo, widget_alvo)

    # 4. Trata o retorno
    if resultado:
        tipo_status = resultado[0]
        mensagem = resultado[1]

        if tipo_status == "Erro":
            messagebox.showerror(tipo_status, mensagem)
        elif tipo_status == "Aviso":
            messagebox.showwarning(tipo_status, mensagem)
        elif tipo_status == "Sucesso":
            if dados["tipo"] == "slider":
                btn_converter_txt_slider.config(state="disabled") # Correção do erro de sintaxe anterior
            messagebox.showinfo(tipo_status, mensagem)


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
    # 1. Primeiro, criamos uma nova aba de texto para receber o arquivo
    adicionar_aba("texto")
    
    # 2. Pegamos o ID da aba que acabamos de criar (a aba ativa)
    aba_atual = root.nametowidget(tabControl.select())
    dados = abas_controle.get(aba_atual)
    
    # 3. Pegamos os widgets específicos dessa nova aba
    widget_codigo = dados["codigo"]
    widget_linhas = dados["linha_num"] # Aquela numeração lateral

    # 4. Chamamos sua função de abrir arquivo, passando os widgets da aba atual
    resultado = manarq.abrir_arquivo_txt(widget_codigo, widget_linhas)

    if resultado:
        tipo = resultado[0]
        message = resultado[1]

        if tipo == "Erro":
            messagebox.showerror(tipo, message)
            # Se deu erro ao abrir, podemos fechar a aba vazia que criamos
            tabControl.forget(aba_atual)
            del abas_controle[aba_atual]
        elif tipo == "Sucesso":
            # Atualizamos o título da aba com o nome do arquivo
            tabControl.tab(aba_atual, text=f"{manarq.nome_arquivo} ")
            status_label.config(text="Modo: Editor de Texto", fg="yellow")
            messagebox.showinfo(tipo, message)

def acao_compilar():
    # 1. Pega o código da aba aberta
    aba_id = root.nametowidget(tabControl.select())
    txt_widget = abas_controle[aba_id]["codigo"]
    conteudo = txt_widget.get("1.0", "end")

    # 2. Roda o Lexer e o Parser que você já tem
    tokens = programa.lexer(conteudo)
    instrucao, status = programa.parser(tokens)

    # 3. O Parser retorna 'None' no primeiro valor se houver erro
    if status == "Sucesso":
        messagebox.showinfo("Compilador ROBIX", "Sucesso: Código pronto para execução!")
    else:
        # Se resultado for None, 'mensagem' contém o erro com a linha
        messagebox.showerror("Erro de Compilação", status)

def loop_sequencia_txt_thread():
    global executando_loop_txt
    if not executando_loop_txt:
        # 1. Validação inicial ANTES de abrir a thread
        id_aba_string = tabControl.select()
        aba_objeto = root.nametowidget(id_aba_string)
        dados = abas_controle.get(aba_objeto)

        if dados and dados["tipo"] == "texto": # Correção da chave
            conteudo = dados["codigo"].get("1.0", "end")
            tokens = programa.lexer(conteudo)
            instrucoes, status = programa.parser(tokens)
            if status == "Sucesso":
                executando_loop_txt = True
                status_label.config(text=Status_loop_script, fg="red")
                
                # 2. Desabilita a interface na Main Thread (Mais seguro)
                configurar_botoes_interface("disabled")
                
                # 3. Inicia o loop passando o widget necessário
                thread = threading.Thread(target=loop_sequencia_txt, args=(instrucoes,), daemon=True)
                thread.start()
            else:
                messagebox.showerror("Erro de sintaxe", status)
        else:
            messagebox.showwarning("Aviso", "Selecione uma aba de Editor de Texto para o loop.")
    else:
        messagebox.showinfo("Loop", "A sequência já está em execução.")

def loop_sequencia_txt(lista_instrucoes):
    global executando_loop_txt
    try:
        while executando_loop_txt:
            if com.serial_connection and com.serial_connection.is_open:
                # Aqui você deve chamar a execução REAL, não a versão '_thread'
                # para que o loop espere o script terminar antes de começar de novo
                executar_instrucoes(lista_instrucoes) 
                
                # Pausa de segurança entre repetições do loop
                sleep(1) 
            else:
                executando_loop_txt = False
                messagebox.showwarning("Aviso", "Conexão serial perdida.")
                break
    except Exception as e:
        print(f"Erro no loop: {e}")
    finally:
        # 4. Reabilita a interface ao sair do loop (usa root.after para segurança)
        executando_loop_txt = False
        root.after(0, lambda: configurar_botoes_interface("normal"))
        aba_objeto = root.nametowidget(tabControl.select())
        dados = abas_controle.get(aba_objeto)
        if dados:
            if dados["tipo"] == "texto":
                status_label.config(text=Status_script, fg="cyan")
            elif dados["tipo"] == "slider":
                status_label.config(text=Status_slider, fg="yellow")  
        else:
            status_label.config(text="")

def executar_instrucoes(lista_instrucoes):
    global executando_loop_txt

    def rodar_lista(lista):
        for cmd in lista:
            if not executando_loop_txt: break
            
            if cmd["tipo"] == "MOVE":
                com.enviar_comando_serial(cmd["servo"], cmd["posicao"])
            
            elif cmd["tipo"] == "CALL":
                nome = cmd["metodo"]
                if nome in programa["metodos"]:
                    # RECURSIVIDADE: O executor chama a si mesmo para rodar o método
                    rodar_lista(programa["metodos"][nome])
                else:
                    print(f"Erro: Método {nome} não definido.")

    # Inicia a execução pelo bloco principal
    rodar_lista(programa["principal"])

def configurar_botoes_interface(estado):
    """Função auxiliar para não repetir código de botões"""
    botoes = [btn_salvar, btn_gravar, btn_rodar_arquivo, btn_abrir, btn_novo, btn_simular, btn_loop]
    for b in botoes:
        b.config(state=estado)

# Função para iniciar a execução do loop da sequência em uma thread separada, para não travar a interface gráfica
def  loop_sequencia_thread():
    global executando_loop
    if not executando_loop: # Verfica se a flag de execução é falsa
        executando_loop = True
        status_label.config(text=Status_loop_slider, fg="red")
        thread = threading.Thread(target=loop_sequencia, daemon=True) # Cria uma thread para executar a função de loop da sequência
        thread.start() # Inicia a thread
    else:
        # Exibe uma caixa de mensagem informando que o loop da sequência já está em execução para evitar iniciar múltiplas threads de execução
        messagebox.showinfo("Loop", "A sequência já está em execução.")

# Função para ler um arquivo JSON e colocar em loop a sequência
def loop_sequencia():
    global executando_loop
    try:
        # 1. Seleção do Arquivo
        caminho_arquivo = filedialog.askopenfilename(
            defaultextension="json",
            filetypes=[("arquivo JSON", "*.json")],
            title="Abrir Sequência para Loop"
        )
        
        if not caminho_arquivo:
            executando_loop = False
            return # Sai sem travar nada

        # 2. Preparação
        with open(caminho_arquivo, "r") as f:
            sequencia = json.load(f)

        # Desabilita a interface antes de começar o While
        # Usamos root.after para garantir que a UI processe a mudança visual
        root.after(0, lambda: configurar_interface_operacao("disabled"))

        # 3. O Loop de Execução
        while executando_loop:
            if com.serial_connection and com.serial_connection.is_open:
                
                for passo, valores in sequencia.items():
                    if not executando_loop: break 
                    
                    for id_servo, valor in valores.items():
                        if not executando_loop: break
                        
                        com.enviar_comando_serial(id_servo, valor)
                        sleep(0.1) # Reduzi um pouco para o robô não ficar "soluçando"
                    
                    sleep(0.5) # Pausa entre passos da sequência
                
                sleep(1) # Pausa antes de reiniciar a sequência completa
            else:
                messagebox.showwarning("Aviso", "Conexão serial perdida.")
                break    

    except Exception as e:
        messagebox.showerror("Erro", f"Erro no processamento JSON: {str(e)}")
    
    finally:
        # 4. A SEGURANÇA: Independente do que aconteça, a interface volta ao normal
        executando_loop = False
        root.after(0, lambda: configurar_interface_operacao("normal"))
        aba_objeto = root.nametowidget(tabControl.select())
        dados = abas_controle.get(aba_objeto)
        if dados:
            if dados["tipo"] == "texto":
                status_label.config(text=Status_script, fg="cyan")
            elif dados["tipo"] == "slider":
                status_label.config(text=Status_slider, fg="yellow")  
        else:
            status_label.config(text="")


def configurar_interface_operacao(estado):
    botoes = [btn_salvar, btn_gravar, btn_rodar_arquivo, btn_loop, 
              btn_abrir, btn_novo, btn_simular, btn_converter_txt_slider, btn_loop_txt]
    
    for b in botoes:
        try:
            b.config(state=estado)
        except:
            pass # Evita erro se algum botão ainda não foi criado
    

# Função para parar a execução do loop da sequência
def parar_loop():
    global executando_loop, executando_loop_txt
    
    # Verifica se QUALQUER um dos loops está rodando
    if executando_loop or executando_loop_txt:
        # 1. Sinaliza para as threads pararem
        executando_loop = False 
        executando_loop_txt = False
        
        # 2. Usa a nossa função auxiliar para resetar a interface
        # O root.after garante que a interface atualize sem conflito de threads
        root.after(0, lambda: configurar_interface_operacao("normal"))
        
        messagebox.showinfo("Loop", "A sequência em loop foi parada.")
    else:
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
        resultado = nav.subir_valor_slider(root.nametowidget(tabControl.select()), abas_controle)

        if resultado:
            messagebox.showinfo(resultado[0], resultado[1])
    elif tipo_mudanca == "Down":
        resultado = nav.descer_valor_slider(root.nametowidget(tabControl.select()), abas_controle)

        if resultado:
            messagebox.showinfo(resultado[0], resultado[1])

def tecla_pressionada(event):
    aba = root.nametowidget(tabControl.select())
    dados = abas_controle.get(aba)
    if not dados:
        return
    
    if event.keysym == "Right" and dados["tipo"] == "slider":
        nav.deslocar_servo_direita(root.nametowidget(tabControl.select()), abas_controle)
    elif event.keysym == "Left" and dados["tipo"] == "slider":
        nav.deslocar_servo_esquerda(root.nametowidget(tabControl.select()), abas_controle)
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
    # 1. Identifica qual aba está selecionada no Notebook
    aba_atual = root.nametowidget(tabControl.select())
    
    # 2. Busca os dados dessa aba no nosso dicionário
    dados = abas_controle.get(aba_atual)
    
    # 3. Verifica se é uma aba de texto e se o widget 'codigo' existe
    if dados and dados["tipo"] == "texto":
        conteudo = dados["codigo"].get("1.0", "end")
        tokens = programa.lexer(conteudo)
        instrucoes, status = programa.parser(tokens)
        
        if status == "Sucesso":
            threading.Thread(target=simular, args=(instrucoes,), daemon=True).start()
            status_label.config(text="Executando", fg="yellow")
        else:
            status_label.config(text="Modo: script", fg="green")
            messagebox.showerror("Erro de Sintaxe", status)
    else:
        # Caso o usuário tente rodar o script estando em uma aba de Sliders
        messagebox.showwarning("Aviso", "Selecione uma aba de Editor de Texto para executar o script.")

def simular(lista_instrucoes):
    programa.executar_instrucoes(lista_instrucoes)

def adicionar_aba(tipo):
    # Criar o Frame da aba
    aba_frame = tk.Frame(tabControl, bg=cor_fundo)
    tab_id = f"{len(abas_controle) + 1}"
    titulo = f"new intruction {tab_id} " if tipo == "slider" else f"new script {tab_id} "
    
    tabControl.add(aba_frame, text=f"{titulo}")
    tabControl.select(aba_frame) # Foca na nova aba

    if tipo == "slider":
        # Estrutura interna da aba Slider (Copiado do seu layout original)
        f_slider = tk.Frame(aba_frame, bg=cor_fundo)
        f_slider.pack(fill="both", expand=True)

        btn_simular.config(state="disabled")

        # Criar servos para ESTA aba
        servos_aba = []
        for i,nome in enumerate(nomes):
            novo_servo = comp.Slider(f_slider, nome, i+1, 0, 180)
            servos_aba.append(novo_servo)

        # Preview lateral para ESTA aba
        f_preview = tk.Frame(f_slider, bg=cor_fundo)
        f_preview.pack(side="right", fill="both", padx=20, pady=10)
        tk.Label(f_preview, text="Sequência Atual:", bg=cor_fundo, fg=cor_texto).pack()
        
        txt_preview = tk.Text(f_preview, width=30, height=15, bg="black", fg="#69FA57", state='disabled')
        txt_preview.pack(expand=True, fill="both")
        
        # Salva no dicionário usando o ID da aba como chave
        abas_controle[aba_frame] = {"tipo": "slider", "servos": servos_aba, "preview": txt_preview, "id_slider":0}

    else:

        btn_simular.config(state="normal")

        # Estrutura interna da aba Texto
        f_texto = tk.Frame(aba_frame, bg=cor_fundo)
        f_texto.pack(fill="both", expand=True)
        
        f_editor = tk.Frame(f_texto, bg=cor_fundo)
        f_editor.pack(expand=True, fill="both", padx=20, pady=10)

        linhas_num = tk.Text(f_editor, width=2, padx=5, takefocus=0,
                     font=("Courier New", 12), bg="black", fg="#69FA57", state='disabled')
        linhas_num.pack(side="left", fill="y")
        linhas_num.tag_configure("right", justify='right')

        txt_codigo = tk.Text(f_editor, height=15, width=40, font=("Courier New", 12), 
                             insertbackground="white",bg="black", fg="#69FA57")
        txt_codigo.pack(side="left", expand=True, fill="both")

        # Vincula a função ao teclado para atualizar enquanto você digita
        txt_codigo.bind("<KeyRelease>", lambda e:programa.atualizar_numeracao_linhas(txt_codigo, linhas_num))
        scrollbar = tk.Scrollbar(f_editor)
        # 1. A Scrollbar controla os dois através da sua função existente
        scrollbar.config(command=lambda *args: programa.sincronizar_scroll(linhas_num, txt_codigo, *args))

        # 2. O TEXTO avisa a Scrollbar e FORÇA a numeração a segui-lo (Feedback)
        def sincronizar_ao_rolar_texto(*args):
            # Atualiza a posição da barra de rolagem lateral
            scrollbar.set(*args)
            # Move a numeração de linhas para a mesma posição decimal do texto
            linhas_num.yview_moveto(args[0])

        # Aplica a função de feedback ao widget de código
        txt_codigo.config(yscrollcommand=sincronizar_ao_rolar_texto)
        scrollbar.pack(side="right", fill="y")
        # Salva no dicionário
        abas_controle[aba_frame] = {"tipo": "texto", "codigo": txt_codigo, "linha_num": linhas_num}

def fechar_aba(event):
    # Identifica o que foi clicado exatamente (label ou close)
    elemento = tabControl.identify(event.x, event.y)
    
    # Se o clique foi no elemento que chamamos de 'close' (nosso X)
    if "close" in elemento:
        index = tabControl.index(f"@{event.x},{event.y}")
        # id_aba é o widget frame da aba
        id_aba = tabControl.tabs()[index]
        
        if messagebox.askyesno("Fechar", "Deseja fechar esta sequência?"):
            # Converte a string do widget para o objeto real se necessário
            widget_frame = root.nametowidget(id_aba)
            
            if widget_frame in abas_controle:
                del abas_controle[widget_frame]
            
            tabControl.forget(index)
            return "break" # Impede que o Tkinter processe o clique de seleção da aba

def ao_mudar_aba(event):
    # 1. Identifica a aba que acabou de ficar visível
    id_aba_string = tabControl.select()
    if not id_aba_string: 
        status_label.config(text="")
        return
    
    aba_objeto = root.nametowidget(id_aba_string)
    dados = abas_controle.get(aba_objeto)

    # 2. Lógica de atualização do Status
    if dados:
        if dados["tipo"] == "texto":
            # Pega o nome do arquivo se existir, senão usa "Editor"
            status_label.config(text=Status_script, fg="cyan")
            btn_gravar.config(state="disabled")
            btn_rodar_arquivo.config(state="disabled")
            btn_loop.config(state="disabled")
            btn_converter_txt_slider.config(state="disabled")
            btn_abrir.config(state="normal")
            btn_loop_txt.config(state="normal")
            btn_simular.config(state="normal")
        
        elif dados["tipo"] == "slider":
            status_label.config(text=Status_slider, fg="yellow")
            btn_gravar.config(state="normal")
            btn_rodar_arquivo.config(state="normal")
            btn_loop.config(state="normal")
            btn_converter_txt_slider.config(state="normal")
            btn_abrir.config(state="disabled")
            btn_loop_txt.config(state="disabled")
            btn_simular.config(state="disabled")
            
    else:
        status_label.config(text="")

# Configuração da Janela
root = tk.Tk() # Cor de fundo clara para a janela principal
root.title("Controle ROBIX - Interface de Controle para Robô de 6 Servos")
root.configure(bg=cor_fundo)
root.bind("<Key>", tecla_pressionada) 
root.geometry("1280x750") # Tamanho da janela
try:
    caminho_logo = recurso_caminho("img//meu_logo.ico")
    root.iconbitmap(caminho_logo)
except Exception as e:
    print(f"Erro ao carregar logo: {e}")

imgs = icon.carregar_icones()

# Carrega as imagens para o botão de fechar
img_close = tk.PhotoImage("img_close", file="img/close_normal.png")
img_close_hover = tk.PhotoImage("img_close_hover", file="img/close_hover.png")

# Mova isso para logo após a criação do root
style = ttk.Style()
style.theme_use('clam') # O tema 'clam' permite melhor customização de elementos internos

# Define o layout para incluir o elemento "close"
style.layout("TNotebook.Tab", [
    ("TNotebook.tab", {
        "sticky": "nswe",
        "children": [
            ("TNotebook.padding", {
                "side": "top",
                "sticky": "nswe",
                "children": [
                    ("TNotebook.focus", {
                        "side": "top",
                        "sticky": "nswe",
                        "children": [
                            ("TNotebook.label", {"side": "left", "sticky": ""}),
                            ("TNotebook.close", {"side": "left", "sticky": ""}), # O elemento 'close'
                        ]
                    })
                ]
            })
        ]
    })
])

# Criar o elemento 'close' vinculado às imagens
style.element_create("close", "image", "img_close",
                     ("active", "img_close_hover"), sticky="e")

# Configurações de cores das abas
style.configure("TNotebook", background=cor_fundo, borderwidth=0)
style.configure("TNotebook.Tab", background=cor_aba, foreground=cor_texto, padding=[10, 4])
style.map("TNotebook.Tab", 
          background=[("selected", cor_aba_selecionada)], 
          foreground=[("selected", "black")])

# LabelFrame conforme sua imagem
frame_conexao = tk.LabelFrame(root, text="", font=font_labelFrame, fg=cor_texto, 
                              borderwidth=0, relief="flat", background=cor_fundo, padx=10, pady=10)
frame_conexao.pack(padx=5, fill="x")

tk.Label(frame_conexao, text="", font=("Arial", 12), bg=cor_fundo, fg=cor_texto).pack(side="left", padx=5)

# Combobox (Menu Suspenso)
combo_portas = ttk.Combobox(frame_conexao, width=15, state="readonly")
combo_portas.pack(side="left", padx=5)

# Botão Conectar
btn_conectar = tk.Button(frame_conexao, text="Conectar", font=font_button_conexao,
                         fg=cor_texto, bg=cor_botoes_conexao, activebackground="#93BAFA", command=conectar_desconectar)
btn_conectar.pack(side="left", padx=5)

# Botão extra para atualizar a lista (caso você conecte o USB depois de abrir o app)
btn_refresh = tk.Button(frame_conexao, text="⭯", command=atualizar_portas, font=font_button_conexao,
                        bg=cor_botoes_conexao, fg=cor_texto, activebackground="#93BAFA")
btn_refresh.pack(side="left", padx=5, anchor="center")

# Label para mostrar o status atual (inicialmente preparado para gravar)
status_label = tk.Label(frame_conexao, text=Status_sem_aba, 
                        bg=cor_fundo, fg="#69FA57", font=("Arial", 10, "bold"),
                        height=1)
status_label.pack(side="right", padx=5)

# LabelFrame para barra de tarefas
frame_toolbar = tk.LabelFrame(root, text="", borderwidth=3, font=font_labelFrame, fg=cor_texto,
                              background=cor_fundo, padx=10, pady=10)
frame_toolbar.pack(padx=20, pady=10, fill="x")

# Criando o botão "Novo" na Toolbar
btn_novo = tk.Menubutton(frame_toolbar, image=imgs["new"], width=25, height=25,
                         bg=cor_botoes,relief="raised", activebackground="lightblue")
comp.ToolTip(btn_novo, "Novo")

# Criando o menu que ficará "pendurado" no botão
menu_opcoes = tk.Menu(btn_novo, tearoff=0, bg="white", font=("Arial", 10))

# Adicionando as duas opções que você pediu
menu_opcoes.add_command(label="🎮 Instrução Manual (Sliders)", command=lambda: adicionar_aba("slider"))
menu_opcoes.add_command(label="⌨ Entrada por Texto", command=lambda: adicionar_aba("texto"))
# Conectando o menu ao botão
btn_novo["menu"] = menu_opcoes
btn_novo.pack(side="left", padx=10)

# Botão de salvar
btn_salvar = tk.Button(frame_toolbar, image=imgs["save"], width=25, height=25, 
                        bg=cor_botoes, command=salvar_arquivo, activebackground="lightblue")
btn_salvar.pack(side="left", padx=10)
comp.ToolTip(btn_salvar, "Salvar sequência (Ctrl+S)") # Dica de ferramenta para o botão de salvar, indicando a função e o atalho de teclado correspondente

# Botão abrir arquivo txt
btn_abrir = tk.Button(frame_toolbar, image=imgs["open"], width=25, height=25, 
                       bg=cor_botoes, command=exibir_abrir_arquivo,
                       activebackground="lightblue")
btn_abrir.pack(side="left", padx=10)
comp.ToolTip(btn_abrir, "Abrir arquivo txt (Ctrl+E)")

btn_compilar = tk.Button(frame_toolbar, image=imgs["verificar"], width=25, height=25,
                          command=acao_compilar, bg=cor_botoes, activebackground="lightgreen")
comp.ToolTip(btn_compilar, "Compilar/Verificar Código")
btn_compilar.pack(side="left", padx=5)

btn_simular = tk.Button(frame_toolbar, image=imgs["simulation"], width=25, height=25,
                        bg=cor_botoes, command=executar_script, 
                        activebackground="lightgreen")
btn_simular.pack(side="left", padx=10)
comp.ToolTip(btn_simular, "Simular (Ctrl+Q)")

btn_loop_txt = tk.Button(frame_toolbar, image=imgs["loop_txt"], width=25, height=25,
                        bg=cor_botoes, command=loop_sequencia_txt_thread,
                        activebackground="lightgreen")
btn_loop_txt.pack(side="left", padx=10)
comp.ToolTip(btn_loop_txt, "Loop txt (Ctrl+R)")

# Botão de gravar passo
btn_gravar = tk.Button(frame_toolbar, image=imgs["record"], width=25, height=25,
                        bg=cor_botoes, command=adicionar_passo, activebackground="#FFA07A")
btn_gravar.pack(side="left", padx=10)
comp.ToolTip(btn_gravar, "Gravar (Ctrl+G)")

btn_converter_txt_slider = tk.Button(frame_toolbar, image=imgs["convert"], width=25, height=25,
                        bg=cor_botoes, state="disabled", command=converter_slider_txt,
                        activebackground="#7B68EE")
btn_converter_txt_slider.pack(side="left", padx=10)
comp.ToolTip(btn_converter_txt_slider, "Converter para script (Ctrl+T)")

# Botão de rodar arquivo
btn_rodar_arquivo = tk.Button(frame_toolbar, image=imgs["upload"],  width=25, height=25, 
                              bg=cor_botoes, command=rodar_arquivo, activebackground="#CBC3E3")
btn_rodar_arquivo.pack(side="left", padx=10)
comp.ToolTip(btn_rodar_arquivo, "Rodar arquivo (Ctrl+R)")

# Botão de loop da sequência
btn_loop = tk.Button(frame_toolbar, image=imgs["play"], width=25, height=25, 
                    bg=cor_botoes, command=loop_sequencia_thread, activebackground="lightgreen")
btn_loop.pack(side="left", padx=10)
comp.ToolTip(btn_loop, "Iniciar loop (Ctrl+L)")

# Botão de parar o loop
btn_parar = tk.Button(frame_toolbar, image=imgs["stop"], width=25, height=25, 
                    bg=cor_botoes, command=parar_loop, activebackground="#FF7F7F")
btn_parar.pack(side="left", padx=10)
comp.ToolTip(btn_parar, "Parar loop (Ctrl+P)")

# LabelFrame para os sliders dos servos
frame_servo = tk.LabelFrame(root, text="", font=font_labelFrame, borderwidth=0, 
                            relief="flat", background=cor_fundo, fg=cor_texto, padx=10, pady=10)
frame_servo.pack(fill="both", expand=True, padx=20, pady=5)

# Criar o Notebook dentro do frame_servo
tabControl = ttk.Notebook(frame_servo)
tabControl.pack(fill="both", expand=True)
# Vincula o clique do botão esquerdo (Button-1)
tabControl.bind("<Button-1>", fechar_aba)
# O bind liga o evento de "Troca de Aba" à nossa função
tabControl.bind("<<NotebookTabChanged>>", ao_mudar_aba)

abas_controle = {}

atualizar_portas()

root.mainloop()