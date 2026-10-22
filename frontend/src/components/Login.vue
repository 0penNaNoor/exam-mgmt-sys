<template>
  <div class="card p-4">
    <h4 class="fw-bold mb-3 text-dark">Portal Login</h4>
    <form @submit.prevent="$emit('submit-login', { email, password })">
      <div class="mb-3">
        <label class="form-label fw-bold">Email address:</label>
        <input type="email" class="form-control" v-model="email" required autocomplete="username">
      </div>
      <div class="mb-3">
        <label class="form-label fw-bold">Password:</label>
        <input type="password" class="form-control" v-model="password" required autocomplete="current-password">
      </div>
      <button type="submit" class="btn btn-success w-100" :disabled="loading">Login</button>
    </form>
  </div>
</template>

<script>
export default {
  name: 'Login',
  props: { loading: Boolean },
  data() {
    return { email: '', password: '' }
  }
}
</script>
