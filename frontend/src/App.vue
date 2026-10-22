<template>
  <div id="app">
    <Navbar :currentUser="currentUser" :currentTab="currentTab" @navigate="navigate" @logout="logout" />
    <main class="container my-4">
      <!-- Alerts -->
      <div v-if="alertMessage" :class="'alert alert-' + alertType + ' alert-dismissible fade show'" role="alert">
        {{ alertMessage }}
        <button type="button" class="btn-close" @click="alertMessage = ''"></button>
      </div>

      <!-- Auth Modes -->
      <div v-if="!currentUser" class="row justify-content-center">
        <div class="col-md-5">
          <Login v-if="authMode === 'login'" @submit-login="handleLogin" :loading="loading" />
          <Register v-else @submit-register="handleRegister" :loading="loading" />
        </div>
      </div>

      <!-- Role Views -->
    </main>
  </div>
</template>

<script>
import Navbar from './components/Navbar.vue';
import Login from './components/Login.vue';
import Register from './components/Register.vue';
export default {
  name: 'App',
  components: {
    Navbar,
    Login,
    Register,
  data() {
    return {
      currentUser: null,
      currentTab: 'dashboard',
      authMode: 'login',
      alertMessage: '',
      alertType: 'secondary',
      loading: false,
    };
  }
}
</script>
