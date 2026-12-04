# Cloudera Base trial como origen del agente

Cloudera excluye los clústeres de Runtime en Docker de su soporte. Si la DGX es
una Spark, su CPU es ARM64. La documentación actual de Cloudera contempla ARM64
para determinadas combinaciones. El formulario público de la trial no permite
confirmar qué versión y binarios se entregan, ni que exista una combinación
compatible con el DGX OS de la Spark. Para probar CDP real, usa una VM o un
servidor x86_64 con una distribución certificada para la versión descargada y
accesible desde la DGX. En un equipo DGX x86_64 puedes usar una VM x86_64 local.
Una VM ARM64 en la Spark requiere confirmar el instalador, los parcels y el SO
invitado para la misma versión antes de elegir esa ruta.
[Requisitos de Cloudera](https://docs.cloudera.com/cloudera-manager/7.13.3/cloudera-manager-installation/topics/cdpdc-os-requirements.html) ·
[Matriz de soporte](https://supportmatrix.cloudera.com/) ·
[Arquitectura de la Spark](https://docs.nvidia.com/dgx/dgx-spark-porting-guide/latest/overview.html)

## Instalar el origen

### Prerrequisitos antes del instalador

- **SELinux.** En cada nodo con SELinux, verifica el modo con `getenforce`.
  Si está en `Enforcing`, puedes ponerlo temporalmente en `Permissive` con
  `sudo setenforce 0` en el servidor o VM de CDP. Si reinicias antes de
  terminar, comprueba de nuevo el modo. Tras desplegar Cloudera Manager y
  Runtime, restaura `Enforcing` con `sudo setenforce 1` si era el modo original.
  El script comprueba el modo del host donde se ejecuta.
- **Proxy HTTP, si la red lo requiere.** Configúralo en cada nodo antes de
  probar el acceso al repositorio con su gestor de paquetes.

  | SO | Archivo | Ejemplo |
  | --- | --- | --- |
  | Compatible con RHEL | `/etc/yum.conf` | `proxy=http://proxy.example:3128/` |
  | SLES | `/root/.curlrc` | `--proxy=http://proxy.example:3128/` |
  | Ubuntu | `/etc/apt/apt.conf` | `Acquire::http::Proxy "http://proxy.example:3128";` |

- **Repositorios.** Comprueba desde cada nodo los repositorios del SO y los
  de Cloudera. Si ya configuraste un repositorio local para los paquetes de
  Cloudera Manager, agrega `--local-repo` al comando de instalación. Para
  instalar el Runtime sin Internet también necesitarás un repositorio local
  de parcels accesible desde Cloudera Manager.

[Guía de instalación 7.1.7, sección Trial Installation](https://docs.cloudera.com/cdp-private-cloud-base/7.1.7/installation/cm-installation.pdf#page=44) ·
[Prerrequisitos de la trial 7.3.3](https://docs.cloudera.com/cdp-private-cloud-base/7.3.3/cdp-private-cloud-base-installation/topics/cdpdc-before-you-begin-trial-install.html)

### Descargar e instalar

1. En la DGX, ejecuta `uname -m` y `cat /etc/os-release` para identificar el
   entorno. Para la VM, elige el SO después de conocer la versión que entrega
   Cloudera. Configura un FQDN resoluble y activa OpenSSH Server, incluso si
   instalarás el clúster en un solo nodo. Verifica que Cloudera Manager pueda
   acceder por SSH a todos los nodos por el mismo puerto con root o una cuenta con sudo sin contraseña,
   y que los nodos alcancen los repositorios del SO y de Cloudera.
   [Requisitos de la trial](https://docs.cloudera.com/cdp-private-cloud-base/7.3.3/cdp-private-cloud-base-installation/topics/cdpdc-installing-trial-cluster.html)
2. Inicia sesión o completa el formulario de Cloudera. Descarga
   `cloudera-manager-installer.bin` y cópialo junto con el script al servidor
   que alojará Cloudera Manager. Si el portal entrega credenciales o URL de
   repositorio para la trial, úsalas en el asistente cuando las solicite.
   [Portal de descarga](https://www.cloudera.com/downloads/cdp-private-cloud-trial/cdp-private-cloud-base-trial.html)
3. En el servidor de CDP, desde el repositorio, ejecuta:

   ```bash
   bash scripts/install_cdp_trial.sh --check
   bash scripts/install_cdp_trial.sh --install "$HOME/cloudera-manager-installer.bin"
   ```

   El script revisa el entorno y ejecuta el instalador interactivo oficial.
   Acepta la licencia en pantalla. Cloudera Manager utiliza PostgreSQL
   integrado en este flujo de evaluación.
   [Instalador oficial](https://docs.cloudera.com/cdp-private-cloud-base/7.3.3/cdp-private-cloud-base-installation/topics/cdp-quick-start-streams-run-cm-server-installer.html)
4. Abre `http://<host-cdp>:7180` en la red de laboratorio. Inicia sesión con
   `admin/admin`, cambia la contraseña inicial y selecciona la evaluación de
   60 días. En **Add Cluster**, agrega el host, elige un parcel compatible y
   configura Hive con Hive Metastore y HiveServer2. Usa el almacenamiento y los
   servicios dependientes que indique el asistente para la topología elegida.
   Para HDFS en un solo nodo, configura la replicación de prueba en 1.
   [Asistente del clúster](https://docs.cloudera.com/cdp-private-cloud-base/7.3.3/cdp-private-cloud-base-installation/topics/cdpdc-installation-wizard.html)

## Conectar el agente desde la DGX

Usa el DNS o la IP del **host de HiveServer2** accesible desde la DGX. Da a la
cuenta del agente acceso de lectura a las bases que va a inventariar.
El agente espera `db_production` y `db_consulting` por defecto. Carga el
dataset de prueba en el Hive real con un cliente como Beeline, o cambia
`source.hive.databases` en `config/agent.yaml` a las bases ya disponibles.

```bash
HIVE_HOST=cdp-lab.example HIVE_PORT=10000 SOURCE_MODE=online make agent-probe
```

Usa el puerto configurado en HiveServer2. El probe comprueba conectividad.
Comprueba también que la cuenta pueda ejecutar `SHOW DATABASES`,
`SHOW TABLES IN db_production` y leer una tabla con Beeline, usando la URL
JDBC y la autenticación que indique Cloudera Manager.

El Compose actual del agente propaga host y puerto, y el cliente PyHive usa
por defecto el usuario `hive` y autenticación `NONE`. La conexión del agente
necesitará configuración o cambios adicionales si tu clúster requiere LDAP
con contraseña, Kerberos o transporte TLS/HTTP. Para una prueba local de
Hive/HMS sin CDP oficial, el repositorio ya ofrece `make source-up`.
