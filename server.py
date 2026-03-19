import selectors
import socket

class ChatServer:
    def __init__(self, host='127.0.0.1', port=12345):
        self.host = host
        self.port = port
        self.sel = selectors.DefaultSelector()
        self.client_sockets = []
        self.server_socket = None
        self.running = False

    def start(self):
        # Configuracion inicial del socket del servidor
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_socket.bind((self.host, self.port))
        self.server_socket.listen(5)
        self.server_socket.setblocking(False)

        self.sel.register(self.server_socket, selectors.EVENT_READ, data=None)
        self.running = True
        print(f"[*] Servidor escuchando en {self.host}:{self.port}...")
    
    def aceptar_cliente(self, sock):
        """ Acepta una nueva conexion entrante y la registra para lectura """
        conn, addr = sock.accept()
        print(f"[+] Conexion aceptada de {addr}")
        conn.setblocking(False) 
        self.sel.register(conn, selectors.EVENT_READ, data=addr)
        self.client_sockets.append(conn)
        conn.send("Bienvenido al chat !".encode('utf-8'))
    
    def manejar_cliente(self, key, mask): 
        """ Maneja la comunicacion con un cliente ya conectado """
        sock = key.fileobj
        addr = key.data
        try:
            data = sock.recv(1024)
            if data:
                try:
                    mensaje = data.decode('utf-8')
                    self.broadcast(sock, f"Usuario {addr[1]}: {mensaje}".encode('utf-8'))
                except UnicodeDecodeError:
                    print(f"[!] Datos invalidos recibidos de {addr}, desconectando cliente")
                    self.dar_baja_cliente(sock)
            else:
                print(f"[-] Cliente {addr} se desconecto")
                self.dar_baja_cliente(sock)
        except ConnectionResetError:
            print(f"[!] Cliente {addr} se desconecto abruptamente")
            self.dar_baja_cliente(sock)
    
    def broadcast(self, sender_socket, message):
        """ Envia un mensaje a todos los clientes excepto al remitente """
        for sock in self.client_sockets[:]: 
            if sock != sender_socket:
                try:
                    sock.sendall(message)
                except Exception as e:
                    print(f"[!] Error enviando a un cliente: {e}. Eliminando.")
                    self.dar_baja_cliente(sock)
    
    def dar_baja_cliente(self, sock):
        """ Elimina un cliente de la lista y cierra su conexion """
        if sock in self.client_sockets:
            self.client_sockets.remove(sock)
        try:
            self.sel.unregister(sock)
        except Exception as e:
            print(f"[!] Error al dar de baja al cliente: {e}")
        finally:
            sock.close()
    
    def stop(self):
        """ Detiene el servidor y limpia las conexiones """
        # Si el servidor ya está apagado, salimos para evitar doble ejecución
        if not self.running:
            return

        self.running = False
        for sock in self.client_sockets:
            self.dar_baja_cliente(sock)
        
        self.sel.close() # Cerramos el selector para liberar recursos        

        if self.server_socket:
            self.server_socket.close()
            print("[*] Servidor cerrado limpiamente")
    
    def run(self):
        """ Metodo principal para iniciar el bucle del servidor """
        self.start()
        
        try:
            while self.running:
                # El timeout que el bucle evalue self.running periodicamente
                events = self.sel.select(timeout=1)
                
                for key, mask in events:
                    if key.data is None:
                        self.aceptar_cliente(key.fileobj)
                    else:
                        self.manejar_cliente(key, mask)
        except KeyboardInterrupt:
            print("\n[!] Cerrando el servidor")
        except Exception as e:
            print(f"[!] Error inesperado: {e}")
        finally:
            self.stop()

if __name__ == "__main__":
    server = ChatServer()
    server.run()





