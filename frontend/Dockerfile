# frontend/Dockerfile
FROM nginx:alpine

# Eliminar configuración por defecto de Nginx
RUN rm /etc/nginx/conf.d/default.conf

# Copiar configuración custom
COPY nginx.conf /etc/nginx/nginx.conf

# Copiar el contenido del frontend a la carpeta de Nginx
COPY . /usr/share/nginx/html