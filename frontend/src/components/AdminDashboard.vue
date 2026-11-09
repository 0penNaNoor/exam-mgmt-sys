<template>
  <div>
    <div class="d-flex justify-content-between align-items-center mb-4">
      <h3 class="fw-bold mb-0 text-dark">Admin Dashboard</h3>
      <div class="btn-group">
        <button class="btn btn-outline-dark btn-sm" @click="$emit('trigger-reminders')">Trigger Daily Reminders</button>
        <button class="btn btn-outline-success btn-sm" @click="$emit('trigger-monthly-report')">Generate Monthly Report</button>
      </div>
    </div>

    <div class="row g-3 mb-4">
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Total Courses</div>
            <div class="fs-2 fw-bold text-dark">{{ stats.courses_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Total Examinations</div>
            <div class="fs-2 fw-bold text-dark">{{ stats.examinations_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Students & Examiners</div>
            <div class="fs-2 fw-bold text-dark">{{ stats.students_count || 0 }} / {{ stats.examiners_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Total Bookings</div>
            <div class="fs-2 fw-bold text-dark">{{ stats.bookings_count || 0 }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AdminDashboard',
  props: {
    stats: Object
  }
}
</script>
