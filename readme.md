### Instalar dependencias

- *crea entorno virtual*
python -m venv venv

- *activa entorno*
venv\Scripts\activate

- *instalar requirements*
pip install -r requirements.txt

### Ejecutar el pipeline

python main.py /ruta/completa/a/Tweet

### Ejecutar tests

python -m pytest tests/ -v



### Métricas finales (resultado)

Se pueden ver las métricas finales obtenidas de los inputs en el fichero results.json


### Asunciones

Asumo que un tweet será descartado si tiene más de 10.000 caracteres.
