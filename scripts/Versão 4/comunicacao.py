import serial
import serial.tools.list_ports
import threading

serial_connection = None # Variável global do módulo
conexao = False
porta_fechada = False

def abrir_conexao(porta, baudrate=9600):
    """Tenta abrir a conexão serial e retorna True se conseguir"""
    global serial_connection
    try:
        # Tenta estabelecer a conexão com timeout de 1 segundo
        serial_connection = serial.Serial(porta, baudrate, timeout=1)
        return True
    except Exception as e:
        print(f"Erro ao abrir serial: {e}")
        return False

def fechar_conexao():
    """Fecha a conexão ativa com segurança"""
    global serial_connection, porta_fechada
    try:
        if serial_connection and serial_connection.is_open:
            porta_fechada = True
            serial_connection.close()
            serial_connection = None
        return True
    except Exception as e:
        print(f"Erro ao fechar serial: {e}")
        return False

def listar_portas():
    portas = serial.tools.list_ports.comports()
    return [porta.device for porta in portas]

def verificar_conexao(callback_erro):
    global conexao, serial_connection, porta_fechada
    conexao = True

    while conexao:
        if serial_connection and serial_connection.is_open and not porta_fechada:
            try:
                _ = serial_connection.in_waiting  # Verifica se a conexão ainda está ativa
            except Exception as e:
                conexao = False
                callback_erro()
                serial_connection = None
                break

def iniciar_verificacao(callback_erro):
    thread = threading.Thread(target=verificar_conexao, args=(callback_erro,), daemon=True)
    thread.start()

#Função para enviar o comando Serial para o Arduino, formatado em "id_servo:valor\n"
def enviar_comando_serial(id_servo, valor):
    if serial_connection and serial_connection.is_open:
        comando = f"{id_servo},{valor}\n"
        serial_connection.write(comando.encode())
        
        # BLOQUEIA até o Arduino responder "OK"
        while True:
            if serial_connection.in_waiting > 0:
                resposta = serial_connection.readline().decode().strip()
                if "OK" in resposta:
                    break