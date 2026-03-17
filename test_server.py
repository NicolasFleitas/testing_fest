import pytest
import selectors
from unittest.mock import MagicMock
from server import ChatServer

@pytest.fixture
def servidor():
    """ Fixture para crear un servidor con un socket mock """
    servidor = ChatServer()
    servidor.sel = MagicMock()
    return servidor

def test_aceptar_nuevo_cliente(servidor):
    # 1. Preparacion (Arrange)
    socket_puerta_servidor = MagicMock()
    nuevo_socket_cliente = MagicMock()
    direccion_nuevo_cliente = ('127.0.0.1', 55555)
    # Simular que el socket de la puerta acepta una nueva conexion
    socket_puerta_servidor.accept.return_value = (nuevo_socket_cliente, direccion_nuevo_cliente)

    # 2. Ejecucion (Act)
    servidor.aceptar_cliente(socket_puerta_servidor)

    # 3. Verificacion (Assert)
    assert nuevo_socket_cliente in servidor.client_sockets, "El nuevo socket debe agregarse a la lista de clientes"    
    nuevo_socket_cliente.send.assert_called_once_with("Bienvenido al chat !".encode('utf-8'))
    nuevo_socket_cliente.setblocking.assert_called_once_with(False)    
    servidor.sel.register.assert_called_once_with(nuevo_socket_cliente, selectors.EVENT_READ, data=direccion_nuevo_cliente)