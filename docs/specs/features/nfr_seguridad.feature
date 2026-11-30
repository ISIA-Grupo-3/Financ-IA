# language: es
Funcionalidad: Seguridad y aislamiento
  Como responsable de datos de una ESAL
  Quiero aislamiento estricto entre organizaciones y cifrado
  Para que ningún donante vea datos de otro

  @NFR-10
  Escenario: Aislamiento de datos entre organizaciones
    Dado la organización "Fundación Valle de Laboyos" con convenios y gastos propios
    Cuando otra organización ejecuta 100 intentos de acceso cruzado vía API y MCP
    Entonces se producen 0 fugas de datos entre organizaciones
    Y cada respuesta solo contiene datos del tenant autenticado

  @NFR-10
  Escenario: Cifrado en tránsito y en reposo
    Dado el despliegue de producción de FinancIA
    Cuando se inspecciona la configuración de seguridad
    Entonces el transporte exige TLS 1.2 o superior
    Y los datos en reposo están cifrados con AES-256
