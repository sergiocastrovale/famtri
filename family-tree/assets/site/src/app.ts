import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'

export async function start() {
  const app = createApp(App).use(router)
  await router.isReady()
  app.mount('#app')
}
