<template>
  <div class="card p-4">
    <h4 class="fw-bold mb-3 text-dark">Student Registration</h4>
    <form @submit.prevent="$emit('submit-register', form)">
      <div class="mb-3">
        <label class="form-label fw-bold">Full Name:</label>
        <input type="text" class="form-control" v-model="form.name" required>
      </div>
      <div class="mb-3">
        <label class="form-label fw-bold">Email:</label>
        <input type="email" class="form-control" v-model="form.email" required>
      </div>
      <div class="mb-3">
        <label class="form-label fw-bold">Password:</label>
        <input type="password" class="form-control" v-model="form.password" required>
      </div>
      <div class="mb-3">
        <label class="form-label fw-bold">Department:</label>
        <input type="text" class="form-control" v-model="form.department">
      </div>
      <div class="mb-3">
        <label class="form-label fw-bold">Phone Number:</label>
        <input type="text" class="form-control" v-model="form.phone">
      </div>
      <button type="submit" class="btn btn-success w-100" :disabled="loading">Register Account</button>
    </form>
  </div>
</template>

<script>
export default {
  name: 'Register',
  props: { loading: Boolean },
  data() {
    return {
      form: { name: '', email: '', password: '', department: '', phone: '' }
    }
  }
}
</script>
