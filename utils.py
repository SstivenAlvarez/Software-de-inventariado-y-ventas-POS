'''
utils.py
Funciones de utilidad para validación y formateo de números
'''

def format_number(n):
    """
    Formatea un número entero usando punto como separador de miles.
    Ejemplo: format_number(4000) -> '4.000'
    Si la conversión falla, devuelve la representación tal cual de n.
    """
    try:
        return "{:,}".format(int(n)).replace(",", ".")
    except (ValueError, TypeError):
        return str(n)


def parse_int(s):
    """
    Convierte una cadena con separadores de miles en un entero.
    Ejemplo: '4.000' -> 4000
    Soporta tanto punto (.) como coma (,) como separadores.
    
    Args:
        s: String o número a convertir
        
    Returns:
        int: Número entero, o 0 si la conversión falla
    """
    try:
        # Convertir a string y remover separadores
        s_str = str(s).replace('.', '').replace(',', '').strip()
        return int(s_str) if s_str else 0
    except (ValueError, AttributeError, TypeError):
        return 0


def validate_int(s):
    """
    Validador para Tkinter: solo permite dígitos o cadena vacía.
    Devolver True si la cadena está vacía o contiene solo dígitos.
    """
    return s.isdigit() or s == ""


def setup_integer_entry(entry):
    """
    Configura un Entry de Tkinter para aceptar solo valores enteros.
    Usa el validador validate_int.
    """
    vcmd = entry.register(validate_int)
    entry.config(validate="key", validatecommand=(vcmd, "%P"))


def validar_fecha(fecha_str):
    """
    Valida que una fecha esté en formato YYYY-MM-DD
    
    Args:
        fecha_str: String con la fecha
        
    Returns:
        bool: True si es válida, False si no
    """
    from datetime import datetime
    try:
        datetime.strptime(fecha_str, '%Y-%m-%d')
        return True
    except (ValueError, TypeError):
        return False


def abrir_archivo(ruta):
    """
    Abre un archivo con la aplicación predeterminada del sistema
    Compatible con Windows, macOS y Linux
    
    Args:
        ruta: Ruta del archivo a abrir
    """
    import os
    import platform
    import subprocess
    
    try:
        if platform.system() == 'Windows':
            os.startfile(ruta)
        elif platform.system() == 'Darwin':  # macOS
            subprocess.call(['open', ruta])
        else:  # Linux y otros
            subprocess.call(['xdg-open', ruta])
        return True
    except Exception as e:
        print(f"Error al abrir archivo: {e}")
        return False
