<template>
  <div>
    <h3 class="fw-bold mb-4 text-dark">Examiner Dashboard</h3>
    <div class="row g-3 mb-4">
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Assigned Examinations</div>
            <div class="fs-2 fw-bold text-dark">{{ examinerStats.assigned_exams_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Created Slots</div>
            <div class="fs-2 fw-bold text-dark">{{ examinerStats.slots_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Booked Students</div>
            <div class="fs-2 fw-bold text-dark">{{ examinerStats.booked_students_count || 0 }}</div>
          </div>
        </div>
      </div>
      <div class="col-sm-6 col-lg-3">
        <div class="card h-100">
          <div class="card-body">
            <div class="text-muted small fw-bold text-uppercase">Pending Evaluations</div>
            <div class="fs-2 fw-bold text-dark">{{ examinerStats.pending_evaluations_count || 0 }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'ExaminerDashboard',
  props: {
    examinerStats: Object
  }
}
</script>
