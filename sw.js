// Solo para los avisos (avisos.py): no guarda nada de la app. El iPhone los enseña sin pasar por aquí; esto es para otros navegadores
self.addEventListener('push',e=>{let n;try{n=e.data.json().notification}catch(x){return}
 if(!e.notification)e.waitUntil(self.registration.showNotification(n.title,{body:n.body,lang:n.lang,icon:'icono.png',data:n.navigate}))});
self.addEventListener('notificationclick',e=>{e.notification.close();e.waitUntil(clients.openWindow(e.notification.data))});
