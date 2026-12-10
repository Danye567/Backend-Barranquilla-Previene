# Aporte de integración: servidor

Este documento resume la parte de backend para integrar con las pantallas y con la
base de datos existente. Es un aporte técnico para el documento conjunto de
integración; no sustituye la entrega de DoraHacks ni el ensayo del pitch.

## Arquitectura y flujo de datos

- **API:** FastAPI, bajo `/api`, con documentación interactiva en `/docs`.
- **Base de datos:** MariaDB/MySQL `barranquilla_previene`. Al iniciar, el backend
  comprueba la conexión y refleja el esquema existente; no crea ni migra tablas.
- **Frontend:** React/TypeScript con Vite. Durante desarrollo, `/api` se envía al
  servidor local.
- **Geografía:** las zonas y cauces se leen del GeoJSON del backend. Los inmuebles,
  hogares, eventos y resultados se consultan desde MariaDB.

Flujo recomendado para preparar una demo:

1. Iniciar MariaDB y levantar FastAPI.
2. Iniciar sesión con una cuenta de oficina.
3. Ejecutar `POST /api/riesgos/calcular` para persistir la evaluación de los
   inmuebles.
4. Ejecutar `POST /api/plan/generar` para guardar el plan por zona.
5. Abrir el mapa, la lista priorizada, la ficha y los indicadores desde el
   frontend.

El plan y su simulación usan la misma lógica de riesgo. La simulación calcula el
escenario con los datos actuales sin escribirlo; la ruta de generación guarda el
plan en `plan_zonas`.

## Contrato de autenticación y privacidad

- La sesión de oficina o campo se entrega como cookie `access_token` HttpOnly;
  también se admite JWT Bearer para clientes como Postman.
- La vista pública recibe únicamente geometrías y agregados por zona o barrio.
  Los conteos de riesgo alto/crítico menores que cinco se ocultan.
- Oficina administra los datos y asigna visitas. Campo solo consulta y actualiza
  sus visitas asignadas.
- Las cargas usan vista previa y requieren una segunda solicitud explícita para
  confirmar. Los mensajes a hogares dependen de `acepta_notificaciones`.
- Los datos del proyecto son sintéticos; no deben sustituirse por datos
  personales reales para la demo.

## Limitaciones que deben comunicarse

- Las visitas se asignan manualmente a un usuario de campo activo.
- Completar una visita guarda historial y vuelve a calcular los resultados de
  riesgo; las notificaciones no se envían a un servicio externo.
- El plan estima efectos según las reglas aprobadas; no equivale a una orden real
  de obra ni a una decisión individual de reubicación.
- El backend no modifica el esquema existente. Las limitaciones de auditoría que
  dependen de ese esquema no se pueden resolver sin una migración aprobada.

Para instalación, configuración y comandos, consultar [`README.md`](../README.md).
Los ejemplos de respuesta por ruta están en [`ejemplos_api.md`](./ejemplos_api.md).
