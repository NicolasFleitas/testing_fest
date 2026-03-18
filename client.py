import socket
import threading
import sys
import time

class ChatClient():
    def __init__(self, host='127.0.0.1', port=12345):
        self.host = host
        self.port = port
        self.client_socket = None
        self.conectado = False

    def conectar(self, max_intentos=5, tiempo_espera=3):
        """ Intenta conectar al servidor con reintentos y espera entre ellos. Devuelve True si se conecta, False si falla """
        intento = 0
        while intento < max_intentos:
            try:
                self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                self.client_socket.connect((self.host, self.port))
                self.conectado = True
                print(f"\n[*] Conectado al servidor en {self.host}:{self.port}")
                return True
            except ConnectionRefusedError:
                intento +=1
                if intento < max_intentos:
                    print(f"[!] Intento {intento}/{max_intentos}: No se pudo conectar. Reintentando en {tiempo_espera}s..." )
                    time.sleep(tiempo_espera)
                else:
                    print(f"[!] Se agoto el numero de intentos ({max_intentos}).")
                    return False

    def recibir_mensajes(self):
        """ Bucle para recibir mensajes del servidor hasta que se desconecte o haya un error """
        while self.conectado:
            try:
                data = self.client_socket.recv(1024)
                if not data:
                    if self.conectado:
                        print("\n[!] El servidor ha cerrado la conexion.")
                    self.conectado = False
                    break

                mensaje = data.decode('utf-8').rstrip()
                print(f"\r{' ' * 60}")
                print(f"\r{mensaje}")
                print("\r> ", end="", flush=True)
            except (ConnectionAbortedError, ConnectionResetError):
                if self.conectado:
                    print("\n[!] Conexion interrumpida por el servidor.")
                self.conectado = False
                break
            except UnicodeDecodeError:
                print("Se recibieron datos corruptos")
            except OSError:
                # Ocurre si cerramos el socket intencionalmente o falla la red
                self.conectado = False
                break

    def enviar_mensaje(self, mensaje):
        """ Envia un mensaje al servidor. Devuelve True si se envio, False si hubo un error o el mensaje es invalido """
        if not self.conectado or not self.client_socket:
            return False

        # ----------------------------------------------
        # CODIGO MINIMO PARA PASAR EL TEST
        if not mensaje.strip():
            return False
        # ----------------------------------------------

        try:
            self.client_socket.sendall(mensaje.encode('utf-8'))
            return True
        except BrokenPipeError:
            print("[!] El servidor cerro la conexion")
            self.conectado = False
            return False

    def desconectar(self):
        self.conectado = False
        if self.client_socket:
            self.client_socket.close()


def run_client():
    """ Funcion principal para ejecutar el cliente desde la terminal """
    cliente = ChatClient()
    if not cliente.conectar():
        sys.exit(1)

    print(f"\nEscribe 'salir' para salir.")
    hilo_receptor = threading.Thread(target=cliente.recibir_mensajes, daemon=True)
    hilo_receptor.start()

    try:
        while cliente.conectado:
            print("> ", end="", flush=True)
            mensaje = input("")
            if mensaje.lower() == 'salir':
                break

            # REFACTOR: Si está vacio, solo pedimos input de nuevo
            if not mensaje.strip():
                continue

            enviado = cliente.enviar_mensaje(mensaje)
            if not enviado:
                break # Solo rompemos si realmente falló el envio por red
    except KeyboardInterrupt:
        print("\n[*] Desconectado por el usuario")
    finally:
        cliente.desconectar()
        sys.exit(0)

if __name__ == "__main__":
    run_client()

