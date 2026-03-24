# 💰 App de Control de Gastos y Presupuestos

Aplicación web completa para gestión de gastos personales con backend en Flask, base de datos SQLite y backups automáticos en AWS S3.

## 🚀 Características

- Registro de ingresos y egresos
- Filtrado por mes
- Cálculo automático de saldo
- Eliminación de movimientos individuales o totales
- Backups automáticos en AWS S3 al eliminar todos los movimientos
- Interfaz responsive y moderna

## 🛠️ Tecnologías Utilizadas

- **Frontend**: HTML5, CSS3, JavaScript (Fetch API)
- **Backend**: Python + Flask
- **Base de Datos**: SQLite
- **Almacenamiento en la Nube**: AWS S3
- **Infraestructura**: AWS EC2

## 📋 Requisitos Previos

- Python 3.8 o superior
- Cuenta de AWS Academy (con acceso a EC2 y S3)
- Bucket S3 creado

## 🔧 Instalación Local

1. **Clonar el repositorio**
```bash
git clone <tu-repositorio>
cd expense-app