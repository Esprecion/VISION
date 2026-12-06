<template>
	<Dialog v-model="show" :options="{ title: 'Contract Detail', size: 'xl' }">
		<template #body-content>
			<div v-if="loading" class="loading-state">
				<AppSkeleton variant="text" :rows="3" />
				<AppSkeleton variant="table" :rows="3" :cols="4" />
			</div>
			<div v-else-if="doc" class="contract-detail">
				<div class="cd-header">
					<div>
						<div class="cd-title">{{ dealInfo?.deal_title || doc.deal }}</div>
						<div class="cd-sub">{{ doc.client }}</div>
					</div>
					<div class="cd-header-actions">
						<select
							v-if="canDirectStatusEdit"
							:value="doc.status"
							class="status-select"
							:class="statusClass(doc.status)"
							@change="updateStatus($event.target.value)"
						>
							<option v-for="s in statusOptions" :key="s" :value="s">{{ s }}</option>
						</select>
						<span v-else class="status-select" :class="statusClass(doc.status)">{{
							doc.status
						}}</span>
						<AppButton
							v-if="canFinalize && !editing"
							variant="solid"
							theme="gray"
							size="sm"
							:loading="finalizing"
							@click="showFinalizeConfirm = true"
							>Finalize Contract</AppButton
						>
						<AppButton
							v-if="doc.status === 'Draft' && !editing"
							variant="outline"
							theme="red"
							size="sm"
							:loading="deleting"
							@click="showDeleteConfirm = true"
							>Delete Draft</AppButton
						>
						<AppButton v-if="!editing" variant="outline" size="sm" @click="startEdit">
							{{ isFinalizedLike ? 'Edit Finalized Contract' : 'Edit' }}
						</AppButton>
					</div>
				</div>

				<div v-if="dealInfo" class="dd-section">
					<div class="section-label">Won Deal Reference</div>
					<div class="table-scroll">
						<table class="items-table">
							<thead>
								<tr>
									<th>Product</th>
									<th>Qty</th>
									<th>Price</th>
									<th>Amount</th>
								</tr>
							</thead>
							<tbody>
								<tr v-for="item in dealInfo.items" :key="item.name">
									<td>{{ item.product }}</td>
									<td>{{ item.quantity }}</td>
									<td>{{ peso(item.price) }}</td>
									<td>{{ peso(item.amount) }}</td>
								</tr>
							</tbody>
						</table>
					</div>
					<div class="deal-total">Deal Value: {{ peso(dealInfo.value) }}</div>
				</div>

				<div class="dd-section">
					<div class="section-label">Payment Summary</div>
					<div class="summary-grid">
						<div class="summary-item">
							<span class="summary-label">Contract value</span>
							<span class="summary-value">{{ peso(contractValue) }}</span>
						</div>
						<div class="summary-item">
							<span class="summary-label"
								>{{ firstMilestoneName }} ({{
									percentDisplay(downPaymentPercent)
								}}%)</span
							>
							<span class="summary-value">{{ peso(downPaymentAmount) }}</span>
						</div>
						<div class="summary-item">
							<span class="summary-label">Remaining balance</span>
							<span class="summary-value">{{ peso(remainingBalance) }}</span>
						</div>
						<div class="summary-item">
							<span class="summary-label">Milestones total</span>
							<span class="summary-value">
								{{ peso(viewTotal) }}
								<span :class="{ bad: !viewPercentMatches }"
									>({{ percentDisplay(viewPercentTotal) }}%)</span
								>
							</span>
						</div>
					</div>
					<div v-if="doc.payment_milestones?.length" class="split-list">
						<span
							v-for="(m, i) in doc.payment_milestones"
							:key="m.name || i"
							class="split-chip"
						>
							{{ m.milestone_name }} · {{ percentDisplay(m.payment_percent) }}%
						</span>
					</div>
					<div v-if="hasAmountMismatch" class="warn amount-warn" role="alert">
						<AlertCircleIcon class="warn-icon" aria-hidden="true" />
						<span>
							Stored milestone amounts for {{ doc.name }} total {{ peso(viewTotal) }},
							but the linked deal value is {{ peso(dealVal) }}. Amounts were preserved
							and not recalculated.
						</span>
					</div>
				</div>

				<div class="dd-section">
					<div class="section-label">Payment Milestones</div>
					<div v-if="!editing">
						<div class="table-scroll">
							<table class="items-table">
								<thead>
									<tr>
										<th>Milestone</th>
										<th>Condition</th>
										<th>Percent</th>
										<th>Amount</th>
										<th>Paid</th>
										<th>Invoice</th>
									</tr>
								</thead>
								<tbody>
									<tr v-for="(m, i) in doc.payment_milestones" :key="i">
										<td>{{ m.milestone_name }}</td>
										<td>{{ m.payment_condition || '—' }}</td>
										<td>{{ percentDisplay(m.payment_percent) }}%</td>
										<td>{{ peso(m.amount) }}</td>
										<td>{{ m.is_paid ? 'Yes' : 'No' }}</td>
										<td>
											<template v-if="invoiceFor(m)">{{
												invoiceFor(m).name
											}}</template>
											<AppButton
												v-else-if="canInvoice && !m.is_paid"
												variant="outline"
												size="sm"
												@click="startInvoice(m)"
												>Create Invoice</AppButton
											>
										</td>
									</tr>
								</tbody>
							</table>
						</div>
						<div class="deal-total">
							<span>Milestones total: {{ peso(viewTotal) }}</span>
							<span :class="{ bad: !viewPercentMatches }"
								>{{ percentDisplay(viewPercentTotal) }}%</span
							>
						</div>
						<div v-if="!viewPercentMatches" class="warn">
							<AlertCircleIcon class="warn-icon" aria-hidden="true" />
							Payment split must total 100%.
						</div>
					</div>
					<div v-else class="milestone-rows">
						<div v-if="editAttempted && milestoneMissing" class="warn" role="alert">
							<AlertCircleIcon class="warn-icon" aria-hidden="true" />
							Please complete the milestone details.
						</div>
						<div
							v-for="(m, i) in form.payment_milestones"
							:key="i"
							class="milestone-row"
						>
							<AppTextInput
								v-model="m.milestone_name"
								placeholder="Milestone name"
								:error="
									editAttempted && !String(m.milestone_name || '').trim()
										? 'Required'
										: ''
								"
							/>
							<AppTextInput
								v-model="m.payment_condition"
								placeholder="Payment condition"
								:error="
									editAttempted && !String(m.payment_condition || '').trim()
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
								:error="
									editAttempted && !(Number(m.payment_percent) > 0)
										? 'Required'
										: ''
								"
								@update:model-value="onPercentInput(m, $event)"
							/>
							<AppTextInput
								:model-value="m.amount"
								type="number"
								step="0.01"
								min="0"
								placeholder="Amount"
								@update:model-value="onAmountInput(m, $event)"
							/>
							<label class="paid-check"
								><input type="checkbox" v-model="m.is_paid" /> Paid</label
							>
							<AppButton
								variant="ghost"
								size="sm"
								:icon="XIcon"
								@click="form.payment_milestones.splice(i, 1)"
								aria-label="Remove milestone"
							/>
						</div>
						<AppButton
							variant="outline"
							size="sm"
							class="add-row"
							@click="addMilestone()"
						>
							<template #prefix><PlusIcon aria-hidden="true" /></template>
							Add milestone
						</AppButton>
						<div class="deal-total">
							<span>Total: {{ peso(editTotal) }}</span>
							<span :class="{ bad: !editPercentMatches }"
								>{{ percentDisplay(editPercentTotal) }}%</span
							>
						</div>
						<div v-if="!editPercentMatches" class="warn">
							<AlertCircleIcon class="warn-icon" aria-hidden="true" />
							Payment split must total 100%.
						</div>
					</div>
				</div>

				<div class="dd-section">
					<div class="section-label">Dates</div>
					<div v-if="!editing" class="dates-row">
						<span>Start: {{ doc.start_date || '—' }}</span>
						<span>End: {{ doc.end_date || '—' }}</span>
					</div>
					<div v-else-if="!isFinalizedLike" class="dates-row">
						<AppTextInput label="Start Date" type="date" v-model="form.start_date" />
						<AppTextInput label="End Date" type="date" v-model="form.end_date" />
					</div>
					<div v-else class="hint">Dates cannot be changed on a finalized contract.</div>
				</div>

				<div class="dd-section">
					<div class="section-label">Payment Terms &amp; Conditions</div>
					<div v-if="!editing">
						<div class="terms-text">
							{{
								doc.terms_and_conditions ||
								'No terms written yet. Click Edit to add them.'
							}}
						</div>
					</div>
					<div v-else class="milestone-rows">
						<AppTextInput
							v-if="isFinalizedLike"
							label="Payment terms (days)"
							type="number"
							min="0"
							v-model="form.payment_terms_days"
						/>
						<div class="field">
							<label>Terms and conditions</label>
							<textarea
								v-model="form.terms_and_conditions"
								rows="4"
								placeholder="e.g. Late payments accrue 2% per month. Work starts after the downpayment clears."
							></textarea>
						</div>
					</div>
				</div>

				<div v-if="editing" class="edit-actions">
					<AppButton variant="outline" size="sm" @click="cancelEdit">Cancel</AppButton>
					<AppButton
						variant="solid"
						theme="gray"
						size="sm"
						:loading="saving"
						@click="saveChanges"
						>Save Changes</AppButton
					>
				</div>

				<div class="dd-section comments-section">
					<button class="dd-section-toggle" @click="showComments = !showComments">
						Comments ({{ comments.length }})
						<ChevronDownIcon
							class="dd-toggle-icon"
							:class="{ 'dd-toggle-icon--open': showComments }"
							aria-hidden="true"
						/>
					</button>
					<div v-if="showComments" class="comments-body">
						<AppSkeleton v-if="commentsLoading" variant="text" :rows="2" />
						<template v-else>
							<div v-for="c in comments" :key="c.name" class="comment-item">
								<div class="comment-meta">
									{{ c.comment_by || c.owner }} · {{ formatRelative(c.creation) }}
								</div>
								<div class="comment-content">{{ c.content }}</div>
							</div>
							<div v-if="!comments.length" class="no-comments">No comments yet.</div>
						</template>
						<div class="comment-input-row">
							<textarea
								v-model="newComment"
								placeholder="e.g. Client pushed back on downpayment %, proposed 40/30/30 split..."
								rows="2"
							></textarea>
							<button :disabled="postingComment" @click="postComment">Post</button>
						</div>
					</div>
				</div>

				<RecordHistoryPanel
					doctype="Service Contract"
					:docname="props.contractName"
					:refresh-key="historyRefreshKey"
				/>
			</div>
		</template>
	</Dialog>
	<AppConfirmDialog
		v-model="showFinalizeConfirm"
		title="Finalize Contract"
		message="Finalize this contract?"
		confirm-label="Finalize Contract"
		:loading="finalizing"
		@confirm="finalizeContract"
	/>
	<AppConfirmDialog
		v-model="showDeleteConfirm"
		title="Delete Draft Contract"
		message="Delete this draft contract? This cannot be undone."
		confirm-label="Delete Draft"
		:loading="deleting"
		@confirm="deleteDraft"
	/>
	<FinanceFormDialog
		v-if="canInvoice"
		v-model="showInvoice"
		kind="Invoice"
		:prefill="invoicePrefill"
		@created="onInvoiceCreated"
	/>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { Dialog, call } from 'frappe-ui'
import FinanceFormDialog from '@/components/FinanceFormDialog.vue'
import AppSkeleton from '@/components/ui/AppSkeleton.vue'
import AppTextInput from '@/components/ui/AppTextInput.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppConfirmDialog from '@/components/ui/AppConfirmDialog.vue'
import RecordHistoryPanel from '@/components/ui/RecordHistoryPanel.vue'
import ChevronDownIcon from '~icons/lucide/chevron-down'
import PlusIcon from '~icons/lucide/plus'
import XIcon from '~icons/lucide/x'
import AlertCircleIcon from '~icons/lucide/alert-circle'
import { useToast } from '@/composables/useToast'

const props = defineProps({
	modelValue: Boolean,
	contractName: String,
})
const emit = defineEmits(['update:modelValue', 'updated'])
const { showToast } = useToast()

const show = ref(props.modelValue)
watch(
	() => props.modelValue,
	(v) => (show.value = v)
)
watch(show, (v) => {
	emit('update:modelValue', v)
	if (v && props.contractName) loadAll()
})

const loading = ref(false)
const doc = ref(null)
const dealInfo = ref(null)
const editing = ref(false)
const editAttempted = ref(false)
const saving = ref(false)
const historyRefreshKey = ref(0)
const showFinalizeConfirm = ref(false)
const finalizing = ref(false)
const showDeleteConfirm = ref(false)
const deleting = ref(false)
const form = reactive({
	start_date: '',
	end_date: '',
	payment_terms_days: 30,
	terms_and_conditions: '',
	payment_milestones: [],
})

const statusOptions = ['Draft', 'Under Negotiation', 'Sent to Finance']

const canInvoice = ref(false)
const invoices = ref([])
const showInvoice = ref(false)
const invoicePrefill = ref(null)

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
function percentDisplay(n) {
	return Number(n || 0).toLocaleString('en-PH', {
		maximumFractionDigits: 2,
		minimumFractionDigits: 0,
	})
}

const isFinalizedLike = computed(() => ['Finalized', 'Sent to Finance'].includes(doc.value?.status))
const canFinalize = computed(() => doc.value?.status === 'Draft')
const canDirectStatusEdit = computed(() => !isFinalizedLike.value)

async function loadInvoices() {
	try {
		canInvoice.value =
			(await call('my_custom_app.shared.api.can_create', { doctype: 'Invoice' })) === true
		invoices.value =
			(await call('frappe.client.get_list', {
				doctype: 'Invoice',
				filters: { contract: props.contractName },
				fields: ['name', 'milestone', 'status'],
				limit_page_length: 100,
			})) || []
	} catch (e) {
		invoices.value = []
	}
}
function onInvoiceCreated() {
	loadInvoices()
	emit('updated')
}
function invoiceFor(m) {
	return invoices.value.find((i) => i.milestone === m.milestone_name)
}
function startInvoice(m) {
	invoicePrefill.value = {
		client: doc.value.client,
		contract: props.contractName,
		milestone: m.milestone_name,
		items: [
			{
				item_name: `${m.milestone_name} - ${dealInfo.value?.deal_title || doc.value.deal}`,
				quantity: 1,
				rate: Number(m.amount) || 0,
			},
		],
	}
	showInvoice.value = true
}

async function loadAll() {
	loading.value = true
	try {
		doc.value = await call('frappe.client.get', {
			doctype: 'Service Contract',
			name: props.contractName,
		})
		if (doc.value?.deal) {
			dealInfo.value = await call('frappe.client.get', {
				doctype: 'Deal',
				name: doc.value.deal,
			})
		}
		await loadInvoices()
		await loadComments()
		historyRefreshKey.value += 1
	} finally {
		loading.value = false
	}
}

function startEdit() {
	form.start_date = doc.value.start_date || ''
	form.end_date = doc.value.end_date || ''
	form.payment_terms_days = doc.value.payment_terms_days ?? 30
	form.terms_and_conditions = doc.value.terms_and_conditions || ''
	form.payment_milestones = (doc.value.payment_milestones || []).map((m) => ({
		milestone_name: m.milestone_name || '',
		payment_condition: m.payment_condition || '',
		payment_percent: Number(m.payment_percent) || 0,
		amount: Number(m.amount) || 0,
		is_paid: m.is_paid ? 1 : 0,
	}))
	editAttempted.value = false
	editing.value = true
}

function cancelEdit() {
	editing.value = false
	editAttempted.value = false
}

function onPercentInput(m, value) {
	const percent = Math.max(0, toNumber(value))
	m.payment_percent = round6(percent)
	if (!preservesStoredAmounts.value && dealVal.value > 0) {
		m.amount = round2((dealVal.value * percent) / 100)
	}
}
function onAmountInput(m, value) {
	const amount = Math.max(0, toNumber(value))
	m.amount = round2(amount)
	if (!preservesStoredAmounts.value && dealVal.value > 0) {
		m.payment_percent = round6((amount / dealVal.value) * 100)
	}
}
function addMilestone() {
	form.payment_milestones.push({
		milestone_name: '',
		payment_condition: '',
		payment_percent: 0,
		amount: 0,
		is_paid: 0,
	})
}
const contractValue = computed(() => Number(doc.value?.value) || 0)
const viewTotal = computed(() =>
	(doc.value?.payment_milestones || []).reduce((s, m) => s + (Number(m.amount) || 0), 0)
)
const viewPercentTotal = computed(() =>
	round6(
		(doc.value?.payment_milestones || []).reduce(
			(s, m) => s + (Number(m.payment_percent) || 0),
			0
		)
	)
)
const viewPercentMatches = computed(() => Math.abs(viewPercentTotal.value - 100) < 0.01)
const dealVal = computed(() => Number(dealInfo.value?.value) || 0)
const hasAmountMismatch = computed(
	() => dealVal.value > 0 && Math.abs(viewTotal.value - dealVal.value) >= 0.01
)
const preservesStoredAmounts = computed(() => isFinalizedLike.value || hasAmountMismatch.value)
const editTotal = computed(() =>
	form.payment_milestones.reduce((s, m) => s + (Number(m.amount) || 0), 0)
)
const editPercentTotal = computed(() =>
	round6(form.payment_milestones.reduce((s, m) => s + (Number(m.payment_percent) || 0), 0))
)
const editPercentMatches = computed(() => Math.abs(editPercentTotal.value - 100) < 0.01)
const milestoneMissing = computed(
	() =>
		form.payment_milestones.length === 0 ||
		form.payment_milestones.some(
			(m) =>
				!String(m.milestone_name || '').trim() ||
				!String(m.payment_condition || '').trim() ||
				!(Number(m.payment_percent) > 0)
		)
)

const firstMilestone = computed(
	() =>
		(doc.value?.payment_milestones || [])[0] || {
			milestone_name: 'Down Payment',
			amount: 0,
			payment_percent: 0,
		}
)
const firstMilestoneName = computed(() => firstMilestone.value.milestone_name || 'Down Payment')
const downPaymentAmount = computed(() => Number(firstMilestone.value.amount) || 0)
const downPaymentPercent = computed(() => Number(firstMilestone.value.payment_percent) || 0)
const remainingBalance = computed(() =>
	round2(Math.max(0, contractValue.value - downPaymentAmount.value))
)

async function reloadContract() {
	doc.value = await call('frappe.client.get', {
		doctype: 'Service Contract',
		name: props.contractName,
	})
	historyRefreshKey.value += 1
}

function buildMilestonePayload() {
	return form.payment_milestones.map((m) => ({
		milestone_name: String(m.milestone_name || '').trim(),
		payment_condition: String(m.payment_condition || '').trim(),
		payment_percent: round6(toNumber(m.payment_percent)),
		amount: round2(toNumber(m.amount)),
		is_paid: m.is_paid ? 1 : 0,
	}))
}

async function saveChanges() {
	editAttempted.value = true
	if (milestoneMissing.value || !editPercentMatches.value) return
	saving.value = true
	try {
		const payload = buildMilestonePayload()
		if (isFinalizedLike.value) {
			await call(
				'my_custom_app.business_development.doctype.service_contract.service_contract.edit_finalized_contract',
				{
					name: props.contractName,
					payment_milestones: payload,
					payment_terms_days: Number(form.payment_terms_days) || 0,
					terms_and_conditions: form.terms_and_conditions || '',
				}
			)
			showToast('Finalized Contract Updated')
		} else {
			const updatedDoc = {
				...doc.value,
				start_date: form.start_date || null,
				end_date: form.end_date || null,
				terms_and_conditions: form.terms_and_conditions || '',
				payment_milestones: payload,
			}
			await call('frappe.client.save', { doc: updatedDoc })
		}
		await reloadContract()
		editing.value = false
		await loadComments()
		emit('updated')
	} catch (e) {
		showToast(e?.messages?.[0] || e?.message || 'Failed to save changes', 'error')
	} finally {
		saving.value = false
	}
}

async function finalizeContract() {
	finalizing.value = true
	try {
		await call(
			'my_custom_app.business_development.doctype.service_contract.service_contract.finalize_contract',
			{ name: props.contractName }
		)
		await reloadContract()
		showFinalizeConfirm.value = false
		showToast('Contract Finalized')
		emit('updated')
	} catch (e) {
		showToast(e?.messages?.[0] || e?.message || 'Finalization Failed — Please Retry.', 'error')
	} finally {
		finalizing.value = false
	}
}

async function deleteDraft() {
	deleting.value = true
	try {
		await call('frappe.client.delete', {
			doctype: 'Service Contract',
			name: props.contractName,
		})
		showDeleteConfirm.value = false
		show.value = false
		showToast('Draft Contract Deleted')
		emit('updated')
	} catch (e) {
		showToast(e?.messages?.[0] || e?.message || 'Failed to delete draft', 'error')
	} finally {
		deleting.value = false
	}
}

async function updateStatus(newStatus) {
	await call('frappe.client.set_value', {
		doctype: 'Service Contract',
		name: props.contractName,
		fieldname: 'status',
		value: newStatus,
	})
	doc.value.status = newStatus
	historyRefreshKey.value += 1
	emit('updated')
}

function statusClass(status) {
	return {
		'status-draft': status === 'Draft',
		'status-negotiation': status === 'Under Negotiation',
		'status-finalized': status === 'Finalized',
		'status-sent': status === 'Sent to Finance',
	}
}

// --- Comments ---
const comments = ref([])
const commentsLoading = ref(false)
const showComments = ref(false)
const newComment = ref('')
const postingComment = ref(false)

async function loadComments() {
	commentsLoading.value = true
	try {
		const res = await call('frappe.client.get_list', {
			doctype: 'Comment',
			filters: { reference_doctype: 'Service Contract', reference_name: props.contractName },
			fields: ['name', 'content', 'comment_by', 'creation', 'owner'],
			order_by: 'creation desc',
			limit_page_length: 100,
		})
		comments.value = res || []
	} finally {
		commentsLoading.value = false
	}
}

async function postComment() {
	if (!newComment.value.trim()) return
	postingComment.value = true
	try {
		await call('frappe.client.insert', {
			doc: {
				doctype: 'Comment',
				comment_type: 'Comment',
				reference_doctype: 'Service Contract',
				reference_name: props.contractName,
				content: newComment.value.trim(),
			},
		})
		newComment.value = ''
		await loadComments()
	} finally {
		postingComment.value = false
	}
}

function formatRelative(dateStr) {
	const d = new Date(dateStr)
	return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

function peso(n) {
	return '₱' + Number(n || 0).toLocaleString('en-PH')
}
</script>

<style scoped>
.loading-state {
	display: flex;
	flex-direction: column;
	gap: var(--space-4);
}
.contract-detail {
	display: flex;
	flex-direction: column;
	gap: var(--space-4);
}
.cd-header {
	display: flex;
	justify-content: space-between;
	align-items: flex-start;
	gap: var(--space-3);
	flex-wrap: wrap;
}
.cd-title {
	font-size: var(--fs-lg);
	font-weight: 700;
	color: var(--color-gray-900);
}
.cd-sub {
	font-size: var(--fs-sm);
	color: var(--color-gray-600);
	margin-top: var(--space-1);
}
.cd-header-actions {
	display: flex;
	align-items: center;
	gap: var(--space-2);
	flex-wrap: wrap;
}
.dd-section {
	border-top: 1px solid var(--color-gray-200);
	padding-top: var(--space-4);
}
.record-history {
	margin-top: var(--space-4);
}
.section-label {
	font-size: var(--fs-xs);
	font-weight: 600;
	color: var(--color-gray-600);
	text-transform: uppercase;
	margin-bottom: var(--space-2);
	letter-spacing: 0.03em;
}
.table-scroll {
	overflow-x: auto;
}
.items-table {
	width: 100%;
	border-collapse: collapse;
	min-width: 420px;
}
.items-table th,
.items-table td {
	text-align: left;
	padding: var(--space-2);
	font-size: var(--fs-sm);
	border-bottom: 1px solid var(--color-gray-100);
	white-space: nowrap;
}
.items-table th {
	color: var(--color-gray-600);
	font-weight: 600;
}
.deal-total {
	margin-top: var(--space-2);
	font-weight: 600;
	font-size: var(--fs-sm);
	color: var(--color-gray-900);
	font-variant-numeric: tabular-nums;
}
.summary-grid {
	display: grid;
	grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
	gap: var(--space-3);
}
.summary-item {
	display: flex;
	flex-direction: column;
	gap: var(--space-1);
	padding: var(--space-3);
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-md);
	background: var(--color-gray-50);
}
.summary-label {
	font-size: var(--fs-xs);
	font-weight: 600;
	color: var(--color-gray-600);
	text-transform: uppercase;
	letter-spacing: 0.03em;
}
.summary-value {
	font-size: var(--fs-sm);
	font-weight: 600;
	color: var(--color-gray-900);
	font-variant-numeric: tabular-nums;
}
.split-list {
	display: flex;
	flex-wrap: wrap;
	gap: var(--space-2);
	margin-top: var(--space-3);
}
.split-chip {
	padding: var(--space-1) var(--space-2);
	border-radius: var(--radius-full);
	background: var(--brand-100);
	color: var(--brand-700);
	font-size: var(--fs-xs);
	font-weight: 600;
}
.bad {
	color: var(--color-red-700);
}
.hint {
	font-size: var(--fs-xs);
	color: var(--color-gray-600);
}
.amount-warn {
	padding: var(--space-2) var(--space-3);
	border: 1px solid var(--color-red-200);
	border-radius: var(--radius-sm);
	background: var(--color-red-50);
}
.milestone-rows {
	display: flex;
	flex-direction: column;
	gap: var(--space-2);
}
.milestone-row {
	display: grid;
	grid-template-columns: minmax(120px, 1fr) minmax(140px, 1.2fr) 90px 120px auto 28px;
	gap: var(--space-2);
	align-items: center;
}
.paid-check {
	font-size: var(--fs-xs);
	color: var(--color-gray-600);
	display: flex;
	align-items: center;
	gap: var(--space-1);
	cursor: pointer;
}
.add-row {
	width: fit-content;
	margin-top: var(--space-1);
}
.dates-row {
	display: flex;
	gap: var(--space-6);
	font-size: var(--fs-sm);
	color: var(--color-gray-900);
	flex-wrap: wrap;
}
.field {
	display: flex;
	flex-direction: column;
	gap: var(--space-1);
}
.field label {
	font-size: var(--fs-xs);
	color: var(--color-gray-600);
	font-weight: 500;
}
.field textarea {
	border: 1px solid var(--color-gray-300);
	border-radius: var(--radius-sm);
	padding: var(--space-2);
	font-size: var(--fs-sm);
	font-family: inherit;
	color: var(--color-gray-900);
	background: var(--color-white);
}
.field textarea:focus {
	border-color: var(--color-amber-700);
}
.edit-actions {
	display: flex;
	justify-content: flex-end;
	gap: var(--space-2);
}
.status-select {
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-full);
	padding: var(--space-1) var(--space-3);
	font-size: var(--fs-xs);
	font-weight: 600;
	cursor: pointer;
	font-family: inherit;
}
.status-draft {
	background: var(--color-gray-100);
	color: var(--color-gray-600);
}
.status-negotiation {
	background: var(--color-amber-100);
	color: var(--color-amber-700);
}
.status-finalized {
	background: var(--color-blue-100);
	color: var(--color-blue-700);
}
.status-sent {
	background: var(--color-emerald-100);
	color: var(--color-emerald-800);
}
.dd-section-toggle {
	display: inline-flex;
	align-items: center;
	gap: var(--space-1);
	background: none;
	border: none;
	cursor: pointer;
	font-weight: 600;
	color: var(--color-gray-900);
	font-size: var(--fs-sm);
	padding: 0;
	font-family: inherit;
}
.dd-toggle-icon {
	width: 14px;
	height: 14px;
	color: var(--color-gray-500);
	transition: transform 150ms ease;
}
.dd-toggle-icon--open {
	transform: rotate(180deg);
}
.comments-body {
	margin-top: var(--space-3);
}
.comment-item {
	padding: var(--space-3) 0;
	border-bottom: 1px solid var(--color-gray-100);
}
.comment-meta {
	font-size: var(--fs-xs);
	color: var(--color-gray-600);
	margin-bottom: var(--space-1);
}
.comment-content {
	font-size: var(--fs-sm);
	color: var(--color-gray-900);
	white-space: pre-wrap;
}
.no-comments {
	color: var(--color-gray-600);
	font-size: var(--fs-sm);
	padding: var(--space-2) 0;
}
.comment-input-row {
	display: flex;
	gap: var(--space-2);
	margin-top: var(--space-3);
	align-items: flex-start;
}
.comment-input-row textarea {
	flex: 1;
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-sm);
	padding: var(--space-2);
	font-family: inherit;
	resize: vertical;
	font-size: var(--fs-sm);
	color: var(--color-gray-900);
}
.comment-input-row textarea:focus {
	border-color: var(--color-amber-700);
}
.comment-input-row button {
	background: var(--color-amber-700);
	color: white;
	border: none;
	border-radius: var(--radius-sm);
	padding: var(--space-2) var(--space-4);
	cursor: pointer;
	font-family: inherit;
	font-size: var(--fs-sm);
	font-weight: 500;
}
.comment-input-row button:hover:not(:disabled) {
	background: var(--color-amber-800);
}
.comment-input-row button:disabled {
	opacity: 0.5;
	cursor: not-allowed;
}
.terms-text {
	white-space: pre-wrap;
	font-size: var(--fs-sm);
	color: var(--color-gray-700);
	margin-top: var(--space-2);
}
.warn {
	display: flex;
	align-items: flex-start;
	gap: var(--space-1);
	margin-top: var(--space-2);
	font-size: var(--fs-xs);
	color: var(--color-red-700);
}
.warn-icon {
	width: 14px;
	height: 14px;
	flex-shrink: 0;
	margin-top: 1px;
}
@media (max-width: 640px) {
	.milestone-row {
		grid-template-columns: 1fr 120px;
	}
}
</style>
