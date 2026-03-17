import pytest
from unittest.mock import MagicMock
from client import ChatClient

def test_evitar_mensaje_vacio():
    
    # Preparacion (Setup)
    cliente = ChatClient()
    cliente.conectado = True
    cliente.client_socket = MagicMock() 

    # Ejecucion (Accion)
    # Intentamos enviar un mensaje vacio y uno con solo espacios
    resultado_vacio = cliente.enviar_mensaje("")
    resultado_espacios = cliente.enviar_mensaje("     ")

    # Verificacion (Assert)
    # Esperamos a que la funcion nos devuelva False al rechazar el mensaje
    assert resultado_vacio is False, "El cliente no deberia enviar mensajes vacios"
    assert resultado_espacios is False, "El cliente no deberia enviar mensajes de solo espacios"

    # Asegurarnos de que el metodo 'sendall' del socket NUNCA fue llamado
    cliente.client_socket.sendall.assert_not_called()