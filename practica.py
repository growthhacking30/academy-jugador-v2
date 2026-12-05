# -*- coding: utf-8 -*-
"""Catálogo de máquinas y plataformas de PRÁCTICA LIBRE y legal. Son entornos creados para que practiques con permiso.
El juego no ataca nada por ti: te muestra qué son, sus reglas, cómo entrar y si están en línea. Verifica las reglas vigentes en cada sitio."""
import socket, threading

# id, nombre, tipo, nivel, url, probe(host,port)|None, cómo empezar (comandos o pasos), reglas
MAQUINAS = [
 dict(id="scanme", nombre="scanme.nmap.org", tipo="En línea · objetivo de escaneo", nivel="Fácil", url="http://scanme.nmap.org", probe=("scanme.nmap.org", 80),
      como=["nmap -F scanme.nmap.org   (escaneo rápido de puertos comunes)", "nmap -sV -p 22,80 scanme.nmap.org   (versiones)"],
      reglas="Lo ofrece el proyecto Nmap para probar la herramienta. Escaneos moderados; nada de ataques ni escaneos masivos o repetidos."),
 dict(id="bandit", nombre="OverTheWire · Bandit", tipo="En línea · SSH (Linux)", nivel="Fácil", url="https://overthewire.org/wargames/bandit/", probe=("bandit.labs.overthewire.org", 2220),
      como=["ssh bandit0@bandit.labs.overthewire.org -p 2220", "Contraseña del nivel 0: bandit0 (cada nivel te da la del siguiente)"],
      reglas="Wargame gratuito de línea de comandos Linux. Sigue las reglas de la web: no estropees el servidor para otros jugadores ni compartas soluciones en público."),
 dict(id="natas", nombre="OverTheWire · Natas", tipo="En línea · web", nivel="Medio", url="https://overthewire.org/wargames/natas/", probe=("natas0.natas.labs.overthewire.org", 80),
      como=["Abre http://natas0.natas.labs.overthewire.org con el navegador", "Usuario natas0 · la contraseña está en la página de bienvenida del reto"],
      reglas="Retos de seguridad web gratuitos. Solo el servidor del reto, solo con tu navegador y tus herramientas."),
 dict(id="picoctf", nombre="picoCTF · picoGym", tipo="En línea · cuenta gratuita", nivel="Fácil-Medio", url="https://picoctf.org", probe=("picoctf.org", 443),
      como=["Crea una cuenta gratuita en picoctf.org", "Entra a picoGym y empieza por retos de categoría General Skills"],
      reglas="Plataforma educativa de Carnegie Mellon con retos retirados abiertos todo el año."),
 dict(id="portswigger", nombre="PortSwigger Web Security Academy", tipo="En línea · cuenta gratuita", nivel="Fácil-Avanzado", url="https://portswigger.net/web-security", probe=("portswigger.net", 443),
      como=["Crea una cuenta gratuita", "Sigue los temas (SQLi, XSS, autenticación…) con laboratorios en el navegador"],
      reglas="Laboratorios web de uso libre. Ataca solo los laboratorios que te asigna la Academy."),
 dict(id="tryhackme", nombre="TryHackMe (plan gratuito)", tipo="En línea · cuenta", nivel="Fácil-Medio", url="https://tryhackme.com", probe=("tryhackme.com", 443),
      como=["Crea una cuenta y conecta por VPN o con AttackBox desde el navegador", "Empieza por las rutas para principiantes"],
      reglas="Máquinas dentro de sus salas; el contenido gratuito es limitado. Respeta sus términos."),
 dict(id="hackthebox", nombre="Hack The Box (cuenta gratuita)", tipo="En línea · cuenta", nivel="Medio-Avanzado", url="https://www.hackthebox.com", probe=("www.hackthebox.com", 443),
      como=["Crea una cuenta y conecta por VPN a su laboratorio", "Empieza con máquinas «Starting Point»"],
      reglas="Solo las máquinas dentro de su red de laboratorio. Respeta sus términos y sus reglas de no compartir soluciones de máquinas activas."),
 dict(id="rootme", nombre="Root-Me", tipo="En línea · cuenta gratuita", nivel="Fácil-Avanzado", url="https://www.root-me.org", probe=("www.root-me.org", 443),
      como=["Crea una cuenta gratuita", "Elige categoría (web, criptografía, forense…)"], reglas="Retos de la plataforma; solo sus servidores de reto."),
 dict(id="vulnhub", nombre="VulnHub (máquinas descargables)", tipo="Descarga · VirtualBox/VMware", nivel="Medio-Avanzado", url="https://www.vulnhub.com", probe=None,
      como=["Descarga una VM en vulnhub.com y ábrela en VirtualBox con red «host-only»", "Conecta tu equipo atacante a la misma red host-only"],
      reglas="Corren en TU equipo: es tu laboratorio y por eso es legal. Mantenlas en red aislada, no las expongas a Internet."),
 dict(id="metasploitable", nombre="Metasploitable 2/3 (autoalojada)", tipo="Descarga · VM vulnerable a propósito", nivel="Medio", url="https://docs.rapid7.com/metasploit/metasploitable-2/", probe=None,
      como=["Descarga la VM desde la documentación de Rapid7", "Arráncala en red host-only/aislada y escanéala con nmap desde tu equipo"],
      reglas="Es vulnerable por diseño: NUNCA en una red con Internet o con otras personas."),
 dict(id="juiceshop", nombre="OWASP Juice Shop (autoalojada)", tipo="Descarga · aplicación web vulnerable", nivel="Fácil-Avanzado", url="https://owasp.org/www-project-juice-shop/", probe=None,
      como=["Con Docker: docker run -p 3000:3000 bkimminich/juice-shop", "Abre http://localhost:3000 y prueba los retos de la tabla de puntuación"],
      reglas="Aplicación de práctica en tu equipo; no la publiques en Internet."),
 dict(id="dvwa", nombre="DVWA (autoalojada)", tipo="Descarga · aplicación web vulnerable", nivel="Fácil", url="https://github.com/digininja/DVWA", probe=None,
      como=["Instálala en un servidor local (Docker o LAMP) en red aislada", "Elige el nivel de seguridad (low/medium/high) y practica SQLi/XSS"],
      reglas="Solo en tu laboratorio local, nunca en un servidor público."),
]

def probe(m, timeout=3):
    if not m.get("probe"): return None
    try: socket.create_connection(m["probe"], timeout=timeout).close(); return True
    except Exception: return False

def estado_todas(timeout=3):
    """{id: True|False|None} comprobando en paralelo (hilos)."""
    res = {}
    def w(m): res[m["id"]] = probe(m, timeout)
    th = [threading.Thread(target=w, args=(m,), daemon=True) for m in MAQUINAS]
    for t in th: t.start()
    for t in th: t.join(timeout + 1)
    return res
