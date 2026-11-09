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
      <AdminDashboard v-if="currentUser && currentUser.role === 'admin' && currentTab === 'dashboard'" :stats="stats" />
      <ExaminerDashboard v-if="currentUser && currentUser.role === 'examiner' && currentTab === 'examiner_dashboard'" :examinerStats="examinerStats" />
      <StudentDashboard v-if="currentUser && currentUser.role === 'student' && currentTab === 'student_dashboard'" :studentStats="studentStats" :exportLoading="exportLoading" @export="triggerExport" />
      <AnalyticsChart v-if="currentUser && currentUser.role === 'admin' && currentTab === 'analytics'" />
    </main>
  </div>
</template>

<script>
import Navbar from './components/Navbar.vue';
import Login from './components/Login.vue';
import Register from './components/Register.vue';
import AdminDashboard from './components/AdminDashboard.vue';
import ExaminerDashboard from './components/ExaminerDashboard.vue';
import StudentDashboard from './components/StudentDashboard.vue';
import AnalyticsChart from './components/AnalyticsChart.vue';

export default {
  name: 'App',
  components: {
    Navbar,
    Login,
    Register,
    AdminDashboard,
    ExaminerDashboard,
    StudentDashboard,
    AnalyticsChart
  },
  data() {
    return {
      currentUser: null,
      currentTab: 'dashboard',
      authMode: 'login',
      alertMessage: '',
      alertType: 'secondary',
      loading: false,
      exportLoading: false,
      stats: {},
      examinerStats: {},
      studentStats: {}
    };
  }
}
</script>
