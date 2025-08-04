import json

with open("data/ventas.json", "r", encoding="utf-8") as f:
    data = json.load(f)

# Arregla los que están como dict vacío (incorrecto)
for fecha in data:
    if isinstance(data[fecha], dict) and not data[fecha]:
        print(f"Corrigiendo {fecha} de {{}} a []")
        data[fecha] = []

with open("data/ventas.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=4, ensure_ascii=False)

print("✅ Archivo ventas.json corregido.")
