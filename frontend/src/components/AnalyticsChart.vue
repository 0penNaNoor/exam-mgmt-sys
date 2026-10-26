<template>
  <div class="card mb-4">
    <div class="card-header bg-white py-3">
      <h5 class="mb-0 fw-bold text-dark">Analytics & Statistics</h5>
    </div>
    <div class="card-body">
      <div class="row g-4">
        <div class="col-md-6">
          <div class="border rounded p-3 bg-white">
            <h6 class="fw-bold text-dark mb-3">Examination Capacity vs Booked Slots</h6>
            <div style="position: relative; height: 320px;">
              <canvas id="examCapacityChart"></canvas>
            </div>
          </div>
        </div>
        <div class="col-md-6">
          <div class="border rounded p-3 bg-white">
            <h6 class="fw-bold text-dark mb-3">Evaluation Results Distribution</h6>
            <div style="position: relative; height: 320px;">
              <canvas id="resultsDistributionChart"></canvas>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'AnalyticsChart'
}
</script>
