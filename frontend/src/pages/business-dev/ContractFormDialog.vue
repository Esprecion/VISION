<template>
	<Dialog v-model="show" :options="{ title: 'Draft Contract', size: 'lg' }">
		<template #body-content>
			<div class="form-grid">
				<div v-if="showRequiredPrompt" class="required-banner" role="alert">
					<AlertCircleIcon class="btn-icon" aria-hidden="true" />
					Please complete all required contract details.
				</div>
				<div class="field" :class="{ 'field--invalid': attempted && !form.deal }">
					<label>Won Deal *</label>
					<Autocomplete
						:options="dealOptions"
						:model-value="form.deal"
						@update:modelValue="onDealSelect"
						placeholder="Select a Won deal..."
					/>
					<div v-if="attempted && !form.deal" class="field-error-text">
						Won deal is required.
					</div>
					<div v-if="!dealOptions.length" class="hint">
						No Won deals available — all are either already under contract or none are
						Won yet.
					</div>
				</div>

				<AppTextInput
					v-if="form.client"
					label="Client"
					:model-value="form.client"
					disabled
				/>

				<div v-if="form.deal" class="value-box">
					Project value:
					<b>{{ dealValue > 0 ? peso(dealValue) : 'not set on this deal' }}</b>
				</div>

				<AppTextInput
					v-model="form.contract_title"
					label="Contract Title"
					required
					:error="
						attempted && !form.contract_title.trim()
							? 'Contract title is required.'
							: ''
					"
					placeholder="e.g. Clinic Rollout Service Agreement"
				/>

				<div class="field">
					<label>Scope</label>
					<textarea
						v-model="form.scope"
						rows="2"
						placeholder="e.g. Software rollout, training, and 12-month support."
					></textarea>
				</div>

				<div class="import-row">
					<AppButton variant="ghost" size="sm" @click="showImport = true">
						Import from Service Contract
					</AppButton>
					<ImportDialog
						v-model="showImport"
						kind="contract"
						title="Import from Service Contract"
						@imported="applyImport"
						@unavailable="onImportUnavailable"
					/>
					<span v-if="imported" class="imported-note"
						>Imported — review before saving</span
					>
				</div>

				<div class="field-row">
					<AppTextInput
						label="Start Date"
						type="date"
						required
						v-model="form.start_date"
						:error="attempted && !form.start_date ? 'Start date is required.' : ''"
					/>
					<AppTextInput
						label="End Date"
						type="date"
						required
						v-model="form.end_date"
						:error="attempted && !form.end_date ? 'End date is required.' : ''"
					/>
				</div>

				<div class="field">
					<label>Payment Milestones *</label>
					<AppSelect
						v-if="dealValue > 0"
						v-model="templateChoice"
						:options="[
							{ label: 'Fill from template...', value: '' },
							...TEMPLATES.map((t, i) => ({ label: t.label, value: String(i) })),
						]"
						@update:model-value="applyTemplate($event)"
						class="tpl"
					/>
					<div class="milestone-rows">
						<div v-for="(m, i) in milestones" :key="i" class="milestone-row">
							<AppTextInput
								v-model="m.milestone_name"
								placeholder="e.g. Down Payment"
								class="ms-name"
								:error="
									attempted && !String(m.milestone_name || '').trim()
										? 'Required'
										: ''
								"
							/>
							<AppTextInput
								v-model="m.payment_condition"
								placeholder="Payment condition *"
								class="ms-condition"
								:error="
									attempted && !String(m.payment_condition || '').trim()
										? 'Required'
										: ''
								"
							/>
							<AppTextInput
								:model-value="m.payment_percent"
								type="number"
								step="0.000001"
								min="0"
								max="100"
								placeholder="Percent"
								class="ms-percent"
								:error="
									attempted && !(Number(m.payment_percent) > 0) ? 'Required' : ''
								"
								@update:model-value="onPercentInput(m, $event)"
							/>
							<AppTextInput
								:model-value="m.amount"
								type="number"
								step="0.01"
								min="0"
								placeholder="Amount"
								class="ms-amount"
								@update:model-value="onAmountInput(m, $event)"
							/>
							<AppButton
								variant="ghost"
								size="sm"
								:icon="XIcon"
								@click="milestones.splice(i, 1)"
								aria-label="Remove milestone"
							/>
						</div>
					</div>
					<AppButton variant="outline" size="sm" class="add-row" @click="addMilestone()">
						<template #prefix><PlusIcon aria-hidden="true" /></template>
						Add milestone
					</AppButton>
					<div class="total-row">
						<span>Total: {{ peso(totalValue) }}</span>
						<span class="percent-total" :class="{ bad: !percentMatches }">
							{{ percentTotalDisplay }}%
						</span>
					</div>
					<div v-if="!percentMatches" class="balance bad">
						Payment split must total 100%.
					</div>
					<div v-if="duplicateMilestoneName" class="balance bad">
						Milestone names must be unique — "{{ duplicateMilestoneName }}" is repeated.
					</div>
					<div
						v-else-if="dealValue > 0"
						class="balance"
						:class="{ ok: matches, bad: !matches }"
					>
						Milestones {{ peso(totalValue) }} of {{ peso(dealValue) }}:
						{{
							matches
								? 'fully allocated'
								: remaining > 0
								? peso(remaining) + ' left to allocate'
								: peso(-remaining) + ' over the deal value'
						}}
					</div>
				</div>

				<div class="field">
					<label>Terms and conditions</label>
					<textarea
						v-model="form.terms_and_conditions"
						rows="3"
						placeholder="e.g. Late payments accrue 2% per month. Work starts after the downpayment clears."
					></textarea>
				</div>

				<div v-if="importError" class="error-msg">
					<AlertCircleIcon class="btn-icon" aria-hidden="true" />
					{{ importError }}
				</div>
				<div v-if="createContract.error" class="error-msg">
					<AlertCircleIcon class="btn-icon" aria-hidden="true" />
					{{ createContract.error.messages?.[0] || 'Something went wrong' }}
				</div>
			</div>
		</template>
		<template #actions>
			<AppButton
				variant="solid"
				theme="gray"
				class="w-full"
				:loading="createContract.loading"
				@click="submit"
			>
				Save Draft
			</AppButton>
		</template>
	</Dialog>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { Dialog, Autocomplete, createResource, createListResource, call } from 'frappe-ui'
import XIcon from '~icons/lucide/x'
import PlusIcon from '~icons/lucide/plus'
import AlertCircleIcon from '~icons/lucide/alert-circle'
import AppTextInput from '@/components/ui/AppTextInput.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppSelect from '@/components/ui/AppSelect.vue'
import ImportDialog from '@/components/ui/ImportDialog.vue'

const props = defineProps({
	modelValue: Boolean,
	prefillDealName: String,
	prefillClientName: String,
})
const emit = defineEmits(['update:modelValue', 'created'])

const show = ref(props.modelValue)
const showImport = ref(false)
const importError = ref('')
const imported = ref(false)
const attempted = ref(false)
watch(
	() => props.modelValue,
	(v) => (show.value = v)
)
watch(show, (v) => {
	emit('update:modelValue', v)
	if (v) {
		dealsResource.reload()
		contractsResource.reload()
		importError.value = ''
		imported.value = false
		attempted.value = false
		if (props.prefillDealName) {
			form.deal = props.prefillDealName
			form.client = props.prefillClientName || ''
		}
	}
})

const dealsResource = createListResource({
	doctype: 'Deal',
	fields: ['name', 'deal_title', 'client'],
	filters: { stage: 'Won' },
	pageLength: 100,
	auto: true,
})

const contractsResource = createListResource({
	doctype: 'Service Contract',
	fields: ['deal'],
	pageLength: 200,
	auto: true,
})

const dealOptions = computed(() => {
	const contractedDeals = new Set((contractsResource.data || []).map((c) => c.deal))
	return (dealsResource.data || [])
		.filter((d) => !contractedDeals.has(d.name))
		.map((d) => ({ label: `${d.deal_title} — ${d.client}`, value: d.name }))
})

const form = reactive({
	deal: '',
	client: '',
	contract_title: '',
	scope: '',
	start_date: '',
	end_date: '',
	terms_and_conditions: '',
})

function onDealSelect(val) {
	const dealName = val?.value ?? val ?? ''
	form.deal = dealName
	const matched = (dealsResource.data || []).find((d) => d.name === dealName)
	form.client = matched ? matched.client : ''
}

function round2(n) {
	return Math.round((Number(n) || 0) * 100) / 100
}
function round6(n) {
	return Math.round((Number(n) || 0) * 1000000) / 1000000
}
function toNumber(value) {
	const n = Number(String(value ?? '').replace(/[₱,\s]/g, ''))
	return Number.isFinite(n) ? n : 0
}

function defaultMilestone() {
	return {
		milestone_name: 'Down Payment',
		payment_condition: 'Upon contract signing',
		payment_percent: 0,
		amount: 0,
	}
}

const milestones = ref([defaultMilestone()])
const totalValue = computed(() => milestones.value.reduce((s, m) => s + (Number(m.amount) || 0), 0))
const percentTotal = computed(() =>
	round6(milestones.value.reduce((s, m) => s + (Number(m.payment_percent) || 0), 0))
)
const percentTotalDisplay = computed(() =>
	percentTotal.value.toLocaleString('en-PH', {
		maximumFractionDigits: 2,
		minimumFractionDigits: 0,
	})
)
const percentMatches = computed(() => Math.abs(percentTotal.value - 100) < 0.01)
const duplicateMilestoneName = computed(() => {
	const seen = new Set()
	for (const m of milestones.value) {
		const name = String(m.milestone_name || '').trim()
		const key = name.toLowerCase()
		if (!key) continue
		if (seen.has(key)) return name
		seen.add(key)
	}
	return ''
})

function onPercentInput(m, value) {
	const percent = Math.max(0, toNumber(value))
	m.payment_percent = round6(percent)
	if (dealValue.value > 0) m.amount = round2((dealValue.value * percent) / 100)
}

function onAmountInput(m, value) {
	const amount = Math.max(0, toNumber(value))
	m.amount = round2(amount)
	if (dealValue.value > 0) m.payment_percent = round6((amount / dealValue.value) * 100)
}

function addMilestone() {
	milestones.value.push({
		milestone_name: '',
		payment_condition: '',
		payment_percent: 0,
		amount: 0,
	})
}

function normalizeDate(value) {
	const text = String(value || '').trim()
	return /^\d{4}-\d{2}-\d{2}/.test(text) ? text.slice(0, 10) : ''
}

async function applyImport(values) {
	importError.value = ''
	const matchText = String(values.deal || values.deal_title || '').trim()
	const matchedDeal = (dealsResource.data || []).find(
		(d) => d.name === matchText || d.deal_title === matchText
	)
	const dealName = matchedDeal?.name || values.deal || ''
	onDealSelect(dealName)
	form.client = matchedDeal?.client || values.client || values.client_name || ''
	form.contract_title = String(values.contract_title || '')
	form.scope = String(values.scope || '')
	form.start_date = normalizeDate(values.start_date)
	form.end_date = normalizeDate(values.end_date)
	form.terms_and_conditions = String(values.terms_and_conditions || '')
	await syncDealValue(dealName)
	if (Array.isArray(values.milestones) && values.milestones.length) {
		milestones.value = values.milestones.map((m) => {
			const row = {
				milestone_name: String(m.milestone_name || '').trim(),
				payment_condition: String(m.payment_condition || m.condition || '').trim(),
				payment_percent: round6(toNumber(m.payment_percent)),
				amount: round2(toNumber(m.amount)),
			}
			if (!row.payment_percent && dealValue.value > 0 && row.amount) {
				row.payment_percent = round6((row.amount / dealValue.value) * 100)
			}
			if (!row.amount && dealValue.value > 0 && row.payment_percent) {
				row.amount = round2((dealValue.value * row.payment_percent) / 100)
			}
			return row
		})
	}
	imported.value = true
}

function onImportUnavailable() {
	importError.value = 'Import unavailable. Please enter the details manually.'
}

// Real deal value, read from the database (Deal.value, or the sum of its items)
const dealValue = ref(0)
async function syncDealValue(d) {
	dealValue.value = 0
	if (!d) return 0
	try {
		const doc = await call('frappe.client.get', { doctype: 'Deal', name: d })
		const fromItems = (doc.items || []).reduce((s, i) => s + (Number(i.amount) || 0), 0)
		dealValue.value = Number(doc.value) || fromItems
	} catch (e) {
		dealValue.value = 0
	}
	return dealValue.value
}
watch(
	() => form.deal,
	(d) => syncDealValue(d),
	{ immediate: true }
)

const remaining = computed(() => Math.round((dealValue.value - totalValue.value) * 100) / 100)
const matches = computed(() => dealValue.value <= 0 || Math.abs(remaining.value) < 0.01)

const TEMPLATES = [
	{
		label: '30 / 40 / 30',
		parts: [
			['Down Payment', 'Upon contract signing', 30],
			['Progress payment', 'Upon milestone completion', 40],
			['Final payment', 'Upon project turnover', 30],
		],
	},
	{
		label: '40 / 30 / 30',
		parts: [
			['Down Payment', 'Upon contract signing', 40],
			['Progress payment', 'Upon milestone completion', 30],
			['Final payment', 'Upon project turnover', 30],
		],
	},
	{
		label: '50 / 50',
		parts: [
			['Down Payment', 'Upon contract signing', 50],
			['Final payment', 'Upon project turnover', 50],
		],
	},
	{
		label: '100% upfront',
		parts: [['Down Payment', 'Upon contract signing', 100]],
	},
]
const templateChoice = ref('')
function applyTemplate(i) {
	templateChoice.value = ''
	const t = TEMPLATES[Number(i)]
	if (!t || dealValue.value <= 0) return
	let usedAmount = 0
	let usedPercent = 0
	milestones.value = t.parts.map(([name, condition, pct], idx) => {
		const last = idx === t.parts.length - 1
		const payment_percent = last ? round6(100 - usedPercent) : round6(pct)
		const amount = last
			? round2(dealValue.value - usedAmount)
			: round2((dealValue.value * pct) / 100)
		usedAmount = round2(usedAmount + amount)
		usedPercent = round6(usedPercent + payment_percent)
		return {
			milestone_name: name,
			payment_condition: condition,
			payment_percent,
			amount,
		}
	})
}

const requiredDetailsMissing = computed(
	() =>
		!form.deal ||
		!form.client ||
		!form.contract_title.trim() ||
		!form.start_date ||
		!form.end_date ||
		milestones.value.length === 0 ||
		milestones.value.some(
			(m) =>
				!String(m.milestone_name || '').trim() ||
				!String(m.payment_condition || '').trim() ||
				!(Number(m.payment_percent) > 0)
		)
)
const canSubmit = computed(
	() => !requiredDetailsMissing.value && percentMatches.value && !duplicateMilestoneName.value
)
const showRequiredPrompt = computed(() => attempted.value && requiredDetailsMissing.value)

const createContract = createResource({
	url: 'frappe.client.insert',
	method: 'POST',
})

function submit() {
	attempted.value = true
	if (!canSubmit.value) return
	createContract.submit(
		{
			doc: {
				doctype: 'Service Contract',
				deal: form.deal,
				client: form.client,
				contract_title: form.contract_title || '',
				scope: form.scope || '',
				start_date: form.start_date || null,
				end_date: form.end_date || null,
				terms_and_conditions: form.terms_and_conditions || '',
				payment_milestones: milestones.value.map((m) => ({
					milestone_name: String(m.milestone_name || '').trim(),
					payment_condition: String(m.payment_condition || '').trim(),
					payment_percent: round6(toNumber(m.payment_percent)),
					amount: round2(toNumber(m.amount)),
				})),
			},
		},
		{
			onSuccess: (doc) => {
				emit('created', doc)
				show.value = false
				attempted.value = false
				form.deal = ''
				form.client = ''
				form.contract_title = ''
				form.scope = ''
				form.start_date = ''
				form.end_date = ''
				form.terms_and_conditions = ''
				milestones.value = [defaultMilestone()]
			},
		}
	)
}

function peso(n) {
	return '₱' + Number(n || 0).toLocaleString('en-PH')
}
</script>

<style scoped>
.form-grid {
	display: flex;
	flex-direction: column;
	gap: var(--space-4);
}
.required-banner {
	display: flex;
	align-items: center;
	gap: var(--space-1);
	padding: var(--space-2) var(--space-3);
	border: 1px solid var(--color-red-200);
	border-radius: var(--radius-sm);
	background: var(--color-red-50);
	color: var(--color-red-700);
	font-size: var(--fs-sm);
	font-weight: 500;
}
.field--invalid :deep(input) {
	border-color: var(--color-red-400);
}
.field-error-text {
	font-size: var(--fs-xs);
	color: var(--color-red-600);
}
.field {
	display: flex;
	flex-direction: column;
	gap: var(--space-1);
}
.field label {
	font-size: var(--fs-sm);
	color: var(--color-gray-600);
	font-weight: 500;
}
.field textarea {
	border: 1px solid var(--color-gray-300);
	border-radius: var(--radius-sm);
	padding: var(--space-2) var(--space-3);
	font-size: var(--fs-sm);
	font-family: inherit;
	color: var(--color-gray-900);
	background: var(--color-white);
}
.field textarea:focus {
	border-color: var(--color-amber-700);
}
.field-row {
	display: flex;
	gap: var(--space-3);
	flex-wrap: wrap;
}
.field-row > * {
	flex: 1;
	min-width: 160px;
}
.hint {
	font-size: var(--fs-xs);
	color: var(--color-gray-600);
}
.import-row {
	display: flex;
	align-items: center;
	gap: var(--space-3);
	flex-wrap: wrap;
}
.imported-note {
	font-size: var(--fs-xs);
	color: var(--color-emerald-800);
}
.milestone-rows {
	display: flex;
	flex-direction: column;
	gap: var(--space-2);
	margin-bottom: var(--space-2);
}
.milestone-row {
	display: grid;
	grid-template-columns: minmax(120px, 1fr) minmax(150px, 1.2fr) 100px 120px 28px;
	gap: var(--space-2);
	align-items: center;
}
.add-row {
	width: fit-content;
}
.total-row {
	margin-top: var(--space-2);
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: var(--space-3);
	font-weight: 600;
	font-size: var(--fs-sm);
	color: var(--color-gray-900);
	font-variant-numeric: tabular-nums;
}
.percent-total.bad {
	color: var(--color-red-700);
}

.error-msg {
	display: flex;
	align-items: center;
	gap: var(--space-1);
	color: var(--color-red-600);
	font-size: var(--fs-sm);
}
.w-full {
	width: 100%;
}
.value-box {
	background: var(--color-amber-50);
	border: 1px solid var(--color-amber-200);
	border-radius: var(--radius-md);
	padding: var(--space-3);
	font-size: var(--fs-sm);
	color: var(--color-amber-800);
}
.tpl {
	width: fit-content;
	margin-bottom: var(--space-2);
}
.balance {
	font-size: var(--fs-sm);
	margin-top: var(--space-1);
	font-variant-numeric: tabular-nums;
}
.balance.ok {
	color: var(--color-emerald-800);
}
.balance.bad {
	color: var(--color-red-700);
}
</style>
