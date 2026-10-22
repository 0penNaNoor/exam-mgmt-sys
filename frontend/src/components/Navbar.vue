<template>
  <nav class="navbar navbar-expand-lg bg-white border-bottom py-2">
    <div class="container-fluid px-3">
      <a class="navbar-brand fw-bold text-dark" href="#" @click.prevent="$emit('navigate', 'dashboard')">
        Examination Management Portal
      </a>
      <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#navContent">
        <span class="navbar-toggler-icon"></span>
      </button>
      <div class="collapse navbar-collapse" id="navContent">
        <ul class="navbar-nav me-auto mb-2 mb-lg-0" v-if="currentUser">
          <!-- Admin Tabs -->
          <template v-if="currentUser.role === 'admin'">
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'dashboard'}" href="#" @click.prevent="$emit('navigate', 'dashboard')">Dashboard</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'courses'}" href="#" @click.prevent="$emit('navigate', 'courses')">Courses</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'examinations'}" href="#" @click.prevent="$emit('navigate', 'examinations')">Examinations</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'examiners'}" href="#" @click.prevent="$emit('navigate', 'examiners')">Examiners</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'slots_bookings'}" href="#" @click.prevent="$emit('navigate', 'slots_bookings')">Bookings & Slots</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'analytics'}" href="#" @click.prevent="$emit('navigate', 'analytics')">Analytics</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'history'}" href="#" @click.prevent="$emit('navigate', 'history')">History</a>
            </li>
          </template>

          <!-- Examiner Tabs -->
          <template v-if="currentUser.role === 'examiner'">
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'examiner_dashboard'}" href="#" @click.prevent="$emit('navigate', 'examiner_dashboard')">Dashboard</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'examiner_assigned'}" href="#" @click.prevent="$emit('navigate', 'examiner_assigned')">Assigned Exams</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'examiner_slots'}" href="#" @click.prevent="$emit('navigate', 'examiner_slots')">My Slots</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'examiner_evaluations'}" href="#" @click.prevent="$emit('navigate', 'examiner_evaluations')">Evaluations</a>
            </li>
          </template>

          <!-- Student Tabs -->
          <template v-if="currentUser.role === 'student'">
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'student_dashboard'}" href="#" @click.prevent="$emit('navigate', 'student_dashboard')">Dashboard</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'student_exams'}" href="#" @click.prevent="$emit('navigate', 'student_exams')">Available Exams</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'student_bookings'}" href="#" @click.prevent="$emit('navigate', 'student_bookings')">My Bookings</a>
            </li>
            <li class="nav-item">
              <a class="nav-link" :class="{active: currentTab === 'student_results'}" href="#" @click.prevent="$emit('navigate', 'student_results')">Results & Scores</a>
            </li>
          </template>
        </ul>

        <ul class="navbar-nav ms-auto align-items-center">
          <li class="nav-item me-2" v-if="currentUser">
            <span class="badge bg-secondary me-2 text-capitalize">{{ currentUser.role }}</span>
            <span class="fw-semibold text-dark">{{ currentUser.name }}</span>
          </li>
          <li class="nav-item" v-if="currentUser">
            <button class="btn btn-outline-dark btn-sm" @click="$emit('logout')">Logout</button>
          </li>
        </ul>
      </div>
    </div>
  </nav>
</template>

<script>
export default {
  name: 'Navbar',
  props: {
    currentUser: Object,
    currentTab: String
  }
}
</script>
