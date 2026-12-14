import ctypes
import os
from ctypes import wintypes


class _DataBlob(ctypes.Structure):
    _fields_ = [
        ("cbData", wintypes.DWORD),
        ("pbData", ctypes.POINTER(ctypes.c_byte)),
    ]


def _transformar_dado(valor, descriptografar):
    if os.name != "nt":
        raise OSError("O armazenamento seguro de sessão requer o Windows.")

    entrada = ctypes.create_string_buffer(valor)
    blob_entrada = _DataBlob(
        len(valor),
        ctypes.cast(entrada, ctypes.POINTER(ctypes.c_byte))
    )
    blob_saida = _DataBlob()
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    if descriptografar:
        funcao = crypt32.CryptUnprotectData
        funcao.argtypes = [
            ctypes.POINTER(_DataBlob),
            ctypes.POINTER(wintypes.LPWSTR),
            ctypes.POINTER(_DataBlob),
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(_DataBlob),
        ]
        funcao.restype = wintypes.BOOL
        sucesso = funcao(
            ctypes.byref(blob_entrada),
            None,
            None,
            None,
            None,
            0,
            ctypes.byref(blob_saida)
        )
    else:
        funcao = crypt32.CryptProtectData
        funcao.argtypes = [
            ctypes.POINTER(_DataBlob),
            wintypes.LPCWSTR,
            ctypes.POINTER(_DataBlob),
            ctypes.c_void_p,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(_DataBlob),
        ]
        funcao.restype = wintypes.BOOL
        sucesso = funcao(
            ctypes.byref(blob_entrada),
            "Palco em Cena session token",
            None,
            None,
            None,
            0,
            ctypes.byref(blob_saida)
        )

    if not sucesso:
        raise ctypes.WinError(ctypes.get_last_error())

    try:
        return ctypes.string_at(blob_saida.pbData, blob_saida.cbData)
    finally:
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        kernel32.LocalFree.restype = ctypes.c_void_p
        kernel32.LocalFree(blob_saida.pbData)


def proteger_dado(valor):
    if not valor:
        raise ValueError("Os dados da sessão não podem estar vazios.")
    return _transformar_dado(valor, descriptografar=False)


def descriptografar_dado(dado_protegido):
    if not dado_protegido:
        raise ValueError("Os dados protegidos da sessão não podem estar vazios.")
    return _transformar_dado(dado_protegido, descriptografar=True)
