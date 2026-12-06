<template>
	<span class="status-badge" :class="`status-badge--${tone}`">{{ value || '—' }}</span>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
	value: { type: [String, Number], default: '' },
})

const TONES = {
	Draft: 'neutral',
	'Not started': 'neutral',
	Kickoff: 'neutral',
	Chat: 'neutral',
	Call: 'neutral',
	Sent: 'info',
	Development: 'info',
	Testing: 'info',
	Email: 'info',
	Paid: 'success',
	Deployed: 'success',
	Live: 'success',
	Meeting: 'success',
	Finalized: 'success',
	Overdue: 'danger',
	Down: 'danger',
	'Under Negotiation': 'warning',
	Maintenance: 'warning',
	'Sent to Finance': 'info',
	Inactive: 'danger',
}

const tone = computed(() => TONES[props.value] || 'neutral')
</script>

<style scoped>
.status-badge {
	display: inline-block;
	padding: 2px var(--space-2);
	border-radius: var(--radius-full);
	font-size: var(--fs-xs);
	font-weight: 600;
	white-space: nowrap;
}
.status-badge--neutral {
	background: var(--color-neutral-bg);
	color: var(--color-neutral-text);
}
.status-badge--info {
	background: var(--brand-100);
	color: var(--brand-700);
}
.status-badge--success {
	background: var(--color-emerald-100);
	color: var(--color-emerald-800);
}
.status-badge--warning {
  background: var(--color-amber-800);
  color: var(--color-amber-600);
}
.status-badge--danger {
	background: var(--color-red-100);
	color: var(--color-red-700);
}
</style>
