<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="budget-section card">
      <label class="budget-label" for="budget-slider">
        {{ t('restocking.budgetLabel') }}:
        <span class="budget-value">{{ currencySymbol }}{{ budget.toLocaleString() }}</span>
      </label>
      <input
        id="budget-slider"
        type="range"
        class="budget-slider"
        v-model.number="budget"
        min="1000"
        max="50000"
        step="500"
      />
      <div class="budget-range-labels">
        <span>{{ currencySymbol }}1,000</span>
        <span>{{ currencySymbol }}50,000</span>
      </div>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.itemsToRestock') }}</div>
          <div class="stat-value">{{ recommendations.length }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.totalCost') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ totalCost.toLocaleString() }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ remainingBudget.toLocaleString() }}</div>
        </div>
        <div class="stat-card danger">
          <div class="stat-label">{{ t('restocking.itemsExcluded') }}</div>
          <div class="stat-value">{{ itemsExcluded }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
          <div class="card-actions">
            <span v-if="successMessage" class="success-message">{{ successMessage }}</span>
            <button
              class="place-order-btn"
              :disabled="recommendations.length === 0 || submitting"
              @click="placeOrder"
            >
              {{ submitting ? t('restocking.submitting') : t('restocking.placeOrder') }}
            </button>
          </div>
        </div>

        <div v-if="recommendations.length === 0" class="no-data">
          {{ t('restocking.noRecommendations') }}
        </div>
        <div v-else class="table-container">
          <table class="restocking-table">
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th class="col-number">{{ t('restocking.table.currentDemand') }}</th>
                <th class="col-number">{{ t('restocking.table.forecastedDemand') }}</th>
                <th class="col-number">{{ t('restocking.table.demandGap') }}</th>
                <th class="col-number">{{ t('restocking.table.unitCost') }}</th>
                <th class="col-number">{{ t('restocking.table.restockCost') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in recommendations" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td class="col-number">{{ item.current_demand.toLocaleString() }}</td>
                <td class="col-number"><strong>{{ item.forecasted_demand.toLocaleString() }}</strong></td>
                <td class="col-number">+{{ item.demand_gap.toLocaleString() }}</td>
                <td class="col-number">{{ currencySymbol }}{{ item.unit_cost.toLocaleString() }}</td>
                <td class="col-number"><strong>{{ currencySymbol }}{{ item.restock_cost.toLocaleString() }}</strong></td>
                <td>
                  <span :class="['badge', item.trend]">
                    {{ t('trends.' + item.trend) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, watch } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const currencySymbol = computed(() => {
      return currentCurrency.value === 'JPY' ? '¥' : '$'
    })

    const budget = ref(10000)
    const loading = ref(false)
    const error = ref(null)
    const recommendations = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const itemsExcluded = ref(0)
    const submitting = ref(false)
    const successMessage = ref('')

    // Debounce timer reference
    let debounceTimer = null

    const loadRecommendations = async () => {
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockingRecommendations(budget.value)
        recommendations.value = data.recommendations
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
        itemsExcluded.value = data.items_excluded
      } catch (err) {
        error.value = 'Failed to load restocking recommendations: ' + err.message
        console.error(err)
      } finally {
        loading.value = false
      }
    }

    // Debounce budget slider changes by 300ms
    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        loadRecommendations()
      }, 300)
    })

    const placeOrder = async () => {
      if (recommendations.value.length === 0 || submitting.value) return

      submitting.value = true
      error.value = null
      try {
        await api.submitRestockingOrder({
          items: recommendations.value,
          total_cost: totalCost.value,
          budget: budget.value
        })
        successMessage.value = t('restocking.orderSuccess')
        // Clear success message after 3 seconds
        setTimeout(() => {
          successMessage.value = ''
        }, 3000)
      } catch (err) {
        error.value = 'Failed to submit order: ' + err.message
        console.error(err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(() => loadRecommendations())

    return {
      t,
      currencySymbol,
      translateProductName,
      budget,
      loading,
      error,
      recommendations,
      totalCost,
      remainingBudget,
      itemsExcluded,
      submitting,
      successMessage,
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-section {
  margin-bottom: 1.5rem;
}

.budget-label {
  display: block;
  font-size: 0.938rem;
  font-weight: 600;
  color: #0f172a;
  margin-bottom: 0.75rem;
}

.budget-value {
  color: #2563eb;
  font-size: 1.125rem;
  font-weight: 700;
  margin-left: 0.5rem;
}

.budget-slider {
  width: 100%;
  height: 6px;
  appearance: none;
  background: #e2e8f0;
  border-radius: 3px;
  outline: none;
  cursor: pointer;
}

.budget-slider::-webkit-slider-thumb {
  appearance: none;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #2563eb;
  cursor: pointer;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(37, 99, 235, 0.4);
  transition: box-shadow 0.2s;
}

.budget-slider::-webkit-slider-thumb:hover {
  box-shadow: 0 1px 8px rgba(37, 99, 235, 0.6);
}

.budget-slider::-moz-range-thumb {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #2563eb;
  cursor: pointer;
  border: 2px solid white;
  box-shadow: 0 1px 4px rgba(37, 99, 235, 0.4);
}

.budget-range-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.card-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.success-message {
  font-size: 0.875rem;
  font-weight: 600;
  color: #059669;
  background: #d1fae5;
  padding: 0.375rem 0.75rem;
  border-radius: 6px;
}

.place-order-btn {
  padding: 0.5rem 1.25rem;
  background: #2563eb;
  color: white;
  border: none;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s, opacity 0.2s;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.no-data {
  text-align: center;
  padding: 2.5rem;
  color: #64748b;
  font-size: 0.938rem;
}

/* Fixed table layout */
.restocking-table {
  table-layout: fixed;
  width: 100%;
}

.col-number {
  text-align: right;
  width: 120px;
}
</style>
