import customtkinter as ctk
from customtkinter import CTkLabel, CTkButton, CTkFrame, CTkComboBox, CTkTabview, CTkTextbox, CTkScrollableFrame, CTkOptionMenu
from tkinter import messagebox
from braco_3d_canvas import DesenhoBraco3D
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
estado_real_servos = {1: 90, 2: 90, 3: 90, 4: 90, 5: 90, 6: 90}


# ========== Página Configurações ==========
# Fonte
font_button = ("Arial", 12, "bold")
font_labelFrame = ("Arial", 10, "bold")
font_button_conexao = ("Arial", 12, "bold")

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
    """Gerencia o disparo da gravação e atualização da UI"""
    id_aba_selecionada = tabControl.get()
    
    if not id_aba_selecionada:
        messagebox.showwarning(title="Aviso", message="Selecione a aba manual para gravar.")
        return

    dados = abas_controle.get(id_aba_selecionada)

    if dados and dados.get("tipo") == "slider":
        servos_lista = dados["servos"]
        
        # 1. Tenta gravar no dicionário (manarq agora filtra o que mudou)
        # resultado será ["Sucesso", "Passo X gravado..."] ou ["Aviso", "..."]
        resultado = manarq.adicionar_passo(servos_lista)
        
        if resultado[0] == "Sucesso":
            # 2. SÓ DISPARA O LOG se houve mudança real gravada
            disparar_gravacao_log()
            
            # 3. Habilita o botão de converter, pois agora há dados úteis
            btn_converter_txt_slider.configure(state="normal")
            
            # Feedback opcional (pode ser irritante se gravado muitas vezes)
            # messagebox.showinfo(title=resultado[0], message=resultado[1])
            print(f"LOG: {resultado[1]}") 
        else:
            # Se o manarq retornou "Aviso" (nada mudou), avisamos o usuário
            messagebox.showwarning(title=resultado[0], message=resultado[1])
            
    else:
        messagebox.showwarning(title="Aviso", message="A aba atual não é o modo Manual.")

def formata_dados_log(widget_alvo, valores_servos):
    try:
        texto_acumulado = ""
        
        # Percorre cada servo que foi alterado
        for id_servo, angulo in valores_servos.items():
            # Adiciona o comando de movimento
            texto_acumulado += f"move({id_servo}, {int(angulo)})\n"
            # ADICIONA O SLEEP LOGO APÓS CADA MOVE INDIVIDUAL
            texto_acumulado += "sleep(1.0)\n" 
        
        if texto_acumulado:
            # Função interna para injetar na UI de forma thread-safe
            def atualizar_ui():
                widget_alvo.configure(state="normal")
                widget_alvo.insert(ctk.END, texto_acumulado)
                widget_alvo.see(ctk.END)
                widget_alvo.configure(state="disabled")
            
            # Agenda a atualização na thread principal do CustomTkinter
            root.after(0, atualizar_ui)

    except Exception as e:
        print(f"Erro ao atualizar log: {e}")

def escrever_preview(widget_alvo, comando_texto):
    widget_alvo.configure(state="normal")
    widget_alvo.insert(ctk.END, comando_texto)
    widget_alvo.see(ctk.END)
    widget_alvo.configure(state="disabled")

def disparar_gravacao_log():
    global estado_real_servos # Acessa a memória global do robô
    
    id_aba_selecionada = tabControl.get()
    dados = abas_controle.get(id_aba_selecionada)
    
    if dados and dados["tipo"] == "slider":
        widget_alvo = dados["preview"]
        
        try:
            chaves = list(manarq.Sequencia_temporaria.keys())
            if len(chaves) < 1: return
            
            ultimo_passo_nome = chaves[-1]
            valores_atuais = manarq.Sequencia_temporaria[ultimo_passo_nome]
            
            # DICIONÁRIO FILTRADO: Só o que é DIFERENTE do estado real
            valores_para_log = {}
            
            for id_servo, angulo in valores_atuais.items():
                # Comparação rigorosa: O valor atual é diferente do que o robô já "sabe"?
                if int(angulo) != estado_real_servos.get(id_servo):
                    valores_para_log[id_servo] = angulo
                    # ATUALIZA O ESTADO: Agora o robô "sabe" que está nessa nova posição
                    estado_real_servos[id_servo] = int(angulo)

            # 3. Só escreve no log se houve alteração real
            if valores_para_log:
                t = threading.Thread(target=formata_dados_log, 
                                     args=(widget_alvo, valores_para_log), 
                                     daemon=True)
                t.start()
            else:
                # Se o aluno do PET clicar em gravar sem mexer nada, o log ignora
                print("LOG: Nenhum servo foi alterado. Comando ignorado para manter o script limpo.")

        except Exception as e:
            print(f"Erro ao processar diferencial de log: {e}")

def converter_slider_txt():
    id_aba_selecionada = tabControl.get()
    dados_origem = abas_controle.get(id_aba_selecionada)

    # 1. Validações iniciais (Síncronas)
    if not dados_origem or dados_origem.get("tipo") != "slider":
        messagebox.showwarning("Conversão", "Selecione uma aba de Instrução Manual.")
        return

    linhas_log = dados_origem["preview"].get("1.0", "end-1c").splitlines()
    linhas_limpas = [l for l in linhas_log if l.strip() and not l.startswith("---")]
    conteudo_final = "\n".join(linhas_limpas)

    if not conteudo_final.strip():
        messagebox.showwarning("Conversão", "O log está vazio.")
        return

    # 2. Cria a nova aba (Isso leva alguns milissegundos)
    adicionar_aba("texto")
    
    # 3. AGENDAMENTO: Esperamos 100ms para o CTK terminar de criar a aba
    # Passamos o conteúdo via argumento para a função interna
    root.after(100, lambda: finalizar_conversao_aba(conteudo_final))

def finalizar_conversao_aba(conteudo):
    """Função executada após o delay para garantir que a aba existe"""
    # Agora pegamos a aba que está focada (a nova que adicionar_aba acabou de criar)
    id_aba_destino = tabControl.get()
    dados_destino = abas_controle.get(id_aba_destino)

    if dados_destino and dados_destino.get("tipo") == "texto":
        try:
            widget_codigo = dados_destino["codigo"]
            widget_linhas = dados_destino["linha_num"]

            widget_codigo.delete("1.0", ctk.END)
            widget_codigo.insert("1.0", conteudo)
            
            programa.atualizar_numeracao_linhas(widget_codigo, widget_linhas)
            messagebox.showinfo("Conversão", "Sequência convertida com sucesso!")
        except Exception as e:
            print(f"Erro no agendamento: {e}")
    else:
        # Se ainda assim falhar, tentamos buscar a última aba da lista
        lista_abas = tabControl._segmented_button._value_list
        if lista_abas:
            id_emergencia = lista_abas[-1]
            tabControl.set(id_emergencia)
            # Recursão simples com delay menor para tentar de novo
            root.after(50, lambda: finalizar_conversao_aba(conteudo))

def salvar_arquivo():
    id_aba_selecionada = tabControl.get()
    
    if not id_aba_selecionada:
        messagebox.showwarning(title="Aviso", message="Não há nenhuma aba aberta para salvar.")
        return

    dados = abas_controle.get(id_aba_selecionada)

    if not dados:
        messagebox.showwarning(title="Aviso", message="Não há nenhuma aba aberta para salvar.")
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
            messagebox.showerror(title=tipo_status, message=mensagem)
        elif tipo_status == "Aviso":
            messagebox.showwarning(title=tipo_status, message=mensagem)
        elif tipo_status == "Sucesso":
            if dados["tipo"] == "slider":
                btn_converter_txt_slider.configure(state="disabled")
            messagebox.showinfo(title=tipo_status, message=mensagem)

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
    # 1. Cria a aba (que agora é assíncrona)
    adicionar_aba("texto")
    
    # 2. Em vez de tentar ler os dados agora, agendamos a leitura
    # para depois que o 'montar_conteudo_aba' terminar (que leva 200ms)
    root.after(250, _continuar_abertura_arquivo)

def _continuar_abertura_arquivo():
    id_aba_atual = tabControl.get() 
    dados = abas_controle.get(id_aba_atual)
    
    if dados:
        widget_codigo = dados["codigo"]
        widget_linhas = dados["linha_num"]

        resultado = manarq.abrir_arquivo_txt(widget_codigo, widget_linhas)

        if resultado:
            tipo, message = resultado[0], resultado[1]

            if tipo == "Erro":
                messagebox.showerror(tipo, message)
                tabControl.delete(id_aba_atual)
                if id_aba_atual in abas_controle:
                    del abas_controle[id_aba_atual]
            else:
                # --- RENOMEAÇÃO OFICIAL DO CUSTOMTKINTER ---
                novo_titulo = f"{manarq.nome_arquivo.split(".")[0]}"
                
                try:
                    # 1. Renomeia a aba visualmente e internamente no TabView
                    tabControl.rename(id_aba_atual, novo_titulo)
                    
                    # 2. Sincroniza seu dicionário de controle (ESSENCIAL)
                    # Removemos a chave antiga e inserimos os dados na nova
                    abas_controle[novo_titulo] = abas_controle.pop(id_aba_atual)
                    
                    # 3. Garante que a aba renomeada apareça como selecionada
                    tabControl.set(novo_titulo)
                    
                except Exception as e:
                    print(f"Erro ao usar rename: {e}")
                
                messagebox.showinfo(tipo, message)
                status_label.configure(text=Status_script)
    else:
        print("Erro: Dados da aba não encontrados para abertura.")

def acao_compilar():
    id_aba = tabControl.get()
    
    if not id_aba:
        messagebox.showerror(title="Aviso", message="Nenhuma aba selecionada.")
        return
    
    txt_widget = abas_controle[id_aba]["codigo"]
    conteudo = txt_widget.get("1.0", ctk.END)

    tokens = programa.lexer(conteudo)
    instrucao, status = programa.parser(tokens)

    if status == "Sucesso":
        messagebox.showinfo(title="Compilador ROBIX", message="Sucesso: Código pronto para execução!")
    else:
        messagebox.showerror(title="Erro de Compilação", message=status)

def loop_sequencia_txt_thread():
    global executando_loop_txt
    if not executando_loop_txt:
        id_aba_string = tabControl.get()
        
        if not id_aba_string:
            messagebox.showwarning(title="Aviso", message="Selecione uma aba para executar.")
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
                messagebox.showerror(title="Erro de sintaxe", message=status)
        else:
            messagebox.showwarning(title="Aviso", message="Selecione uma aba de Editor de Texto para o loop.")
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
                root.after(0, lambda: messagebox.showwarning(title="Aviso", message="Conexão serial perdida."))
                break
    except Exception as e:
        print(f"Erro no loop: {e}")
    finally:
        executando_loop_txt = False
        # Garante que os botões de 'Gravar' não voltem se for aba de texto
        root.after(0, restaurar_interface_pos_loop)

def executar_instrucoes(lista_instrucoes):
    global executando_loop_txt

    def rodar_lista(lista):
        if not lista:
            return

        for i, cmd in enumerate(lista):
            if not executando_loop_txt:
                break
            
            try:
                tipo = cmd.get("tipo")
                if tipo == "MOVE":
                    # Verifique se os nomes das chaves ('servo' e 'posicao') 
                    # são IGUAIS aos que você definiu no seu Parser!
                    s = int(cmd["servo"])
                    p = float(cmd["posicao"])
                    
                    # 1. Envia para o Robô Real
                    if com.serial_connection and com.serial_connection.is_open:
                        com.enviar_comando_serial(s, p)

                elif tipo == "SLEEP":
                    time.sleep(cmd["tempo"])

                elif tipo == "CALL":
                    nome_f = cmd["nome"]
                    if nome_f in lista_instrucoes["functions"]:
                        rodar_lista(lista_instrucoes["functions"][nome_f])

            except KeyError as e:
                break # Para a execução pois o dicionário está mal formado
            except Exception as e:
                break

    # Inicia a execução pelo bloco principal do dicionário recebido
    if "principal" in lista_instrucoes and lista_instrucoes["principal"]:
        rodar_lista(lista_instrucoes["principal"])

def configurar_botoes_interface(estado):
    botoes = [btn_salvar, btn_gravar, btn_compilar, btn_rodar_arquivo, btn_abrir, menu_novo, btn_simular, btn_loop, btn_loop_txt]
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
        # O SEGREDO: Agendar a restauração na thread principal
        root.after(0, restaurar_interface_pos_loop)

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
        # Apenas desliga as flags, o 'finally' das threads cuidará do resto
        executando_loop = False
        executando_loop_txt = False
        
        # Opcional: Feedback imediato na UI
        status_label.configure(text="MODO: PARANDO...", text_color="yellow")
        messagebox.showinfo(title="Loop", message="O comando de parada foi enviado.")
    else:
        messagebox.showwarning(title="Loop", message="Nenhuma sequência em loop está em execução.")
        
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
    """Processa as teclas pressionadas"""
    id_aba = tabControl.get()
    
    if not id_aba:
        return
    
    dados = abas_controle.get(id_aba)
    if not dados:
        return
    
    tipo_aba = dados["tipo"]
    
    # ===== NAVEGAÇÃO ENTRE SLIDERS =====
    if event.keysym == "Right":
        resultado = nav.subir_valor_slider(id_aba, abas_controle)
        if resultado:
            messagebox(title=resultado[0], message=resultado[1])
        
    
    elif event.keysym == "Left":
        resultado = nav.descer_valor_slider(id_aba, abas_controle)
        if resultado:
            messagebox(title=resultado[0], message=resultado[1])
        
    
    # ===== CONTROLAR VALOR DO SLIDER SELECIONADO =====
    elif event.keysym == "Up":
        nav.deslocar_servo_esquerda(id_aba, abas_controle)
        
    
    elif event.keysym == "Down":
        nav.deslocar_servo_direita(id_aba, abas_controle)
    
    # ===== ATALHOS EXISTENTES =====
    elif event.keysym.upper() == "S" and (event.state & 0x0004):
        salvar_arquivo()
    
    elif event.keysym.upper() == "G" and (event.state & 0x0004):
        adicionar_passo()
    
    elif event.keysym.upper() == "O" and (event.state & 0x0004):
        exibir_abrir_arquivo()
    
    elif event.keysym.upper() == "R" and (event.state & 0x0004):
        rodar_arquivo()
    
    elif event.keysym.upper() == "L" and (event.state & 0x0004):
        loop_sequencia_thread()
    
    elif event.keysym.upper() == "P" and (event.state & 0x0004):
        parar_loop()
    
    elif event.keysym.upper() == "Q" and (event.state & 0x0004):
        executar_script()

    elif event.keysym == "F9":
        print("Atalho F9: Iniciando Loop Script")
        loop_sequencia_txt_thread()
    
    elif event.keysym == "F10":
        acao_compilar()

    elif (event.state & 0x0004) and (event.state & 0x0001) and event.keysym.upper() == "C":
        converter_slider_txt()

def executar_script():
    """Gatilha a simulação e execução física do script"""
    global executando_loop_txt
    
    id_aba = tabControl.get()
    
    if not id_aba:
        messagebox.showwarning(title="Aviso", message="Nenhuma aba selecionada.")
        return
    
    dados = abas_controle.get(id_aba)
    
    if dados:
        
        if dados["tipo"] == "texto":
            # 1. Tenta pegar o código
            try:
                conteudo = dados["codigo"].get("1.0", "end-1c")
            except Exception as e:
                return

            # 2. Roda o Lexer e Parser
            tokens = programa.lexer(conteudo)
            instrucoes, status = programa.parser(tokens)

            if status == "Sucesso":
                # AQUI É ONDE O MODO MUDA:
                status_label.configure(text="MODO: EXECUTANDO", text_color="#69FA57")
                
                # 3. Dispara a Thread que move o FÍSICO e o 3D
                # Certifique-se que 'executar_instrucoes' trata o hardware
                threading.Thread(target=simular, args=(instrucoes,), daemon=True).start()
            else:
                status_label.configure(text="MODO: ERRO", text_color="#FF5555")
                messagebox.showerror(title="Erro de Sintaxe", message=status)
        else:
            messagebox.showwarning(title="Aviso", message="Abra um script .txt primeiro.")
    else:
        messagebox.showerror(title="Erro Interno", message="Referência da aba perdida.")

def simular(instrucoes):
    global executando_loop_txt
    try:
        # Tente imprimir o tipo das instruções para garantir que chegaram
        executando_loop_txt = True
        executar_instrucoes(instrucoes) 
        
    except NameError as e:
        print(f"ERRO DE NOME: A função 'executar_instrucoes' não foi encontrada! {e}")
    except Exception as e:
        print(f"ERRO DENTRO DA SIMULAÇÃO: {e}")
    finally:
        root.after(0, lambda: status_label.configure(text="Modo: Script", text_color="white"))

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

    gerenciar_botao_fechar()
    
    # 2. ATIVA IMEDIATAMENTE (sem conteúdo ainda)
    tabControl.set(titulo)
    ultimo_tipo_aba = tipo
    
    # 3. MONTA CONTEÚDO EM BACKGROUND (200ms depois, quando já renderizou)
    root.after(200, lambda: montar_conteudo_aba(aba_frame, titulo, tipo))
    
    # 4. ATUALIZA BOTÕES
    root.after(210, lambda: configurar_botoes_por_tipo(tipo))

def fechar_aba_ativa():
    """Fecha a aba selecionada e limpa os dados do sistema"""
    id_aba = tabControl.get()
    
    if not id_aba:
        return

    # No 9º semestre, segurança é prioridade: confirma antes de deletar o script
    if messagebox.askyesno("ROBIX", f"Deseja fechar a aba '{id_aba}'?"):
        try:
            # 1. Remove visualmente
            tabControl.delete(id_aba)
            
            # 2. Remove do dicionário de controle para liberar memória
            if id_aba in abas_controle:
                del abas_controle[id_aba]
            
            # 3. Atualiza o status e os botões se for a última aba
            if not tabControl.get():
                status_label.configure(text=Status_sem_aba)
                configurar_botoes_por_tipo(None)
                btn_x_fechar.place_forget() # Esconde o botão se não houver abas
            else:
                ao_mudar_aba()
        except Exception as e:
            print(f"Erro ao fechar aba: {e}")

def montar_conteudo_aba(aba_frame, titulo, tipo):
    """Monta conteúdo depois que a aba já está visível"""
    if tipo == "slider":
        _criar_aba_slider(aba_frame, titulo)
    else:
        _criar_aba_texto(aba_frame, titulo)

def _criar_aba_slider(aba_frame, titulo):
    """Cria slider com visualização 3D"""
    # Frame principal horizontal
    f_slider = CTkFrame(aba_frame, fg_color=cor_fundo)
    f_slider.pack(fill="both", expand=True, padx=10, pady=10)
    
    # Frame dos sliders (esquerda)
    f_sliders = CTkFrame(f_slider, fg_color=cor_fundo, border_color="#808080", 
                         border_width=1, corner_radius=8)
    f_sliders.pack(side="left", fill="y", padx=10)
    
    # Título
    CTkLabel(f_sliders, text="Controle do Braço", text_color="white", 
            fg_color=cor_fundo, font=("Arial", 12, "bold")).pack(pady=5)
    
    # Frame interno para os sliders
    f_sliders_conteudo = CTkFrame(f_sliders, fg_color=cor_fundo)
    f_sliders_conteudo.pack(fill="both", padx=10, pady=5)
    
    servos_aba = []
    sliders_dict = {}
    
    # Cria sliders
    for i, nome in enumerate(nomes):
        novo_servo = comp.SliderHorizontal(f_sliders_conteudo, nome, i+1, 0, 180)
        servos_aba.append(novo_servo)
        sliders_dict[nome] = novo_servo
    
    # DESENHO 3D DO BRAÇO
    desenho_3d = DesenhoBraco3D(f_slider)
    
    # Função para atualizar
    def atualizar_desenho():
        angulo_tronco = int(sliders_dict["Tronco"].slider.get())
        angulo_ombro = int(sliders_dict["Ombro"].slider.get())
        angulo_cotovelo = int(sliders_dict["Cotovelo"].slider.get())
        angulo_punho_v = int(sliders_dict["Punho V"].slider.get())
        angulo_punho_r = int(sliders_dict["Punho R"].slider.get())
        angulo_garra = int(sliders_dict["Garra"].slider.get())
        
        desenho_3d.atualizar_angulos(
            angulo_tronco, angulo_ombro, angulo_cotovelo,
            angulo_punho_v, angulo_punho_r, angulo_garra
        )
        root.after(100, atualizar_desenho)
    
    root.after(100, atualizar_desenho)
    
    # Preview
    f_preview = CTkFrame(f_slider, fg_color=cor_fundo, border_color="#808080",
                        border_width=1, corner_radius=8)
    f_preview.pack(side="right", fill="both", expand=True, padx=10, pady=10)
    
    CTkLabel(f_preview, text="Sequência Atual:", text_color="white", 
            fg_color=cor_fundo, font=("Arial", 10, "bold")).pack(pady=5)
    
    txt_preview = CTkTextbox(f_preview, width=25, height=400, state="disabled",
                            text_color="#69FA57", fg_color="#1a1a1a")
    txt_preview.pack(fill="both", expand=True, padx=10, pady=10)
    
    abas_controle[titulo] = {
        "tipo": "slider", 
        "servos": servos_aba, 
        "preview": txt_preview, 
        "id_slider": 0
    }

def _criar_aba_texto(aba_frame, titulo):
    """Cria texto em background com scroll sincronizado"""
    f_editor = CTkFrame(aba_frame, fg_color=cor_fundo)
    f_editor.pack(expand=True, fill="both", padx=20, pady=10)

    # 1. Widget de Linhas (Lado Esquerdo)
    # Importante: wrap="none" e activate_scrollbars=False
    linhas_num = CTkTextbox(f_editor, width=45, state="disabled", 
                            text_color="#69FA57", fg_color="#0a0a0a",
                            wrap="none", activate_scrollbars=False)
    linhas_num.pack(side="left", fill="y")

    # 2. Widget de Código (Centro)
    txt_codigo = CTkTextbox(f_editor, text_color="#69FA57", fg_color="#1a1a1a",
                            wrap="none", activate_scrollbars=False)
    txt_codigo.pack(side="left", expand=True, fill="both")

    # 3. A SCROLLBAR MESTRE (Lado Direito)
    # Ela envia o comando de rolagem para os dois widgets ao mesmo tempo
    scroll_geral = ctk.CTkScrollbar(f_editor, 
                                    command=lambda *args: programa.sincronizar_scroll(linhas_num, txt_codigo, *args))
    scroll_geral.pack(side="right", fill="y")

    # 4. VÍNCULO DE RETORNO (Handshake)
    # Faz a barra de rolagem se mover quando o usuário usa a rodinha do mouse ou as setas
    txt_codigo.configure(yscrollcommand=scroll_geral.set)
    linhas_num.configure(yscrollcommand=scroll_geral.set)

    # --- O SEGREDO DO SINCRONISMO VIA MOUSE ---
    # Quando rolar o mouse no código, movemos os números também
    txt_codigo.bind("<MouseWheel>", lambda e: programa.sincronizar_scroll(e, linhas_num, txt_codigo))
    
    # Se estiver no Linux (PET AutoNet costuma usar Ubuntu), precisa desses também:
    txt_codigo.bind("<Button-4>", lambda e: programa.sincronizar_scroll(e, linhas_num, txt_codigo))
    txt_codigo.bind("<Button-5>", lambda e: programa.sincronizar_scroll(e, linhas_num, txt_codigo))

    # Bind para atualizar números ao digitar
    txt_codigo.bind("<KeyRelease>", lambda e: programa.atualizar_numeracao_linhas(txt_codigo, linhas_num))
    
    # Adicionamos a referência da scrollbar no dicionário caso precise resetar
    abas_controle[titulo] = {
        "tipo": "texto", 
        "codigo": txt_codigo, 
        "linha_num": linhas_num,
        "scrollbar": scroll_geral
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

def restaurar_interface_pos_loop():
    """Garante que a interface volte ao estado correto após qualquer loop"""
    # 1. Reativa o menu Novo e o botão de fechar aba
    menu_novo.configure(state="normal")
    gerenciar_botao_fechar()
    
    # 2. Identifica a aba atual e aplica o filtro de botões correto
    id_aba = tabControl.get()
    if id_aba:
        dados = abas_controle.get(id_aba)
        if dados:
            # Chama a função que já sabe o que desativar em cada modo
            configurar_botoes_por_tipo(dados["tipo"])
    else:
        # Se fecharam todas as abas durante o loop, reseta tudo
        configurar_botoes_interface("normal")
        status_label.configure(text=Status_sem_aba)

def configurar_botoes_por_tipo(tipo):
    if tipo == "texto":
        config = [
            (btn_gravar, "disabled"),        # BLOQUEADO
            (btn_rodar_arquivo, "disabled"), # BLOQUEADO
            (btn_loop, "disabled"),          # BLOQUEADO (Play do manual)
            (btn_converter_txt_slider, "disabled"),
            (btn_abrir, "normal"), 
            (btn_loop_txt, "normal"),        # LIBERADO (Play do script)
            (btn_simular, "normal"),
            (btn_salvar, "normal"), 
            (btn_compilar, "normal")
        ]
    else:
        # Lógica para Sliders (Manual)
        config = [
            (btn_gravar, "normal"), 
            (btn_rodar_arquivo, "normal"),
            (btn_loop, "normal"), 
            (btn_converter_txt_slider, "normal"), 
            (btn_loop_txt, "disabled"), 
            (btn_simular, "disabled"),
            (btn_salvar, "normal"), 
            (btn_compilar, "disabled")
        ]
    
    menu_novo.configure(state="normal", require_redraw=False)
    for botao, estado in config:
        try:
            botao.configure(state=estado, require_redraw=False)
        except:
            continue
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
# Vincular a tecla ao root
root.bind("<Key>", tecla_pressionada)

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
comp.ToolTip(btn_salvar, "CTRL+S")
btn_abrir = criar_botao("Abrir", 2, exibir_abrir_arquivo)
comp.ToolTip(btn_abrir, "CTRL+O")
btn_compilar = criar_botao("Compilar", 3, acao_compilar)
comp.ToolTip(btn_compilar, "F10")
btn_simular = criar_botao("Simular", 4, executar_script)
comp.ToolTip(btn_simular, "CTRL+Q")
btn_loop_txt = criar_botao("Loop Txt", 5, loop_sequencia_txt_thread)
comp.ToolTip(btn_loop_txt, "F9")
btn_gravar = criar_botao("Gravar", 6, adicionar_passo)
comp.ToolTip(btn_gravar, "CTRL+G")
btn_converter_txt_slider = criar_botao("Converter", 7, converter_slider_txt)
comp.ToolTip(btn_converter_txt_slider, "CTRL+SHIFT+C")
btn_rodar_arquivo = criar_botao("Rodar", 8, rodar_arquivo)
comp.ToolTip(btn_rodar_arquivo, "CTRL+R")
btn_loop = criar_botao("Play", 9, loop_sequencia_thread)
comp.ToolTip(btn_loop, "CTRL+L")
btn_parar = criar_botao("Stop", 10, parar_loop)
comp.ToolTip(btn_parar, "CTRL+P")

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

btn_x_fechar = CTkButton(tabControl, text="×", width=22, height=22,
                         fg_color="transparent", hover_color="#ff4444",
                         text_color="gray", font=("Arial", 16, "bold"),
                         corner_radius=4, command=fechar_aba_ativa)

# Função para garantir que o botão só apareça quando houver abas
def gerenciar_botao_fechar():
    if tabControl.get():
        # relx=1.0 encosta na direita, x=-35 dá o recuo profissional
        btn_x_fechar.place(relx=1.0, x=-35, y=6)
    else:
        btn_x_fechar.place_forget()

atualizar_portas()


root.bind("<Key>", tecla_pressionada)
root.mainloop()