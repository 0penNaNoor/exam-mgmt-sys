<template>
  <div>
    <div class="d-flex justify-content-between align-items-center mb-4">
      <h3 class="fw-bold mb-0 text-dark">Student Dashboard</h3>
      <div class="dropdown">
        <button class="btn btn-outline-success btn-sm dropdown-toggle" type="button" data-bs-toggle="dropdown" :disabled="exportLoading">
          Export Examination History
        </button>
        <ul class="dropdown-menu dropdown-menu-end">
          <li><a class="dropdown-item" href="#" @click.prevent="$emit('export', 'csv')">Export as CSV</a></li>
          <li><a class="dropdown-item" href="#" @click.prevent="$emit('export', 'html')">Export as HTML</a></li>
          <li><a class="dropdown-item" href="#" @click.prevent="$emit('export', 'pdf')">Export as PDF</a></li>
        </ul>
      </div>
    </div>

    <div class="row g-3 mb-4">
      <div class="col-sm-6 col-lg-4">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Upcoming Examinations</div>
            <div class="fs-2 fw-bold text-dark">{{ studentStats.upcoming_exams_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-4">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Available Exams for Booking</div>
            <div class="fs-2 fw-bold text-dark">{{ studentStats.available_exams_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-4">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Published Results</div>
            <div class="fs-2 fw-bold text-dark">{{ studentStats.published_results_count || 0 }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'StudentDashboard',
  props: {
    studentStats: Object,
    exportLoading: Boolean
  }
}
</script>
