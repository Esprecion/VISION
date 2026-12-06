<template>
	<Dialog v-model="show" :options="{ title: (editName ? 'Edit ' : 'New ') + label, size: 'lg' }">
		<template #body-content>
			<div class="form-grid">
				<template v-if="kind === 'Project'">
					<AppTextInput
						label="Project name *"
						v-model="form.project_name"
						placeholder="e.g. Website build"
						:error="fieldError('project_name')"
					/>
					<AppSelect
						label="Contract (optional)"
						v-model="form.contract"
						:options="contractOptions"
					/>
					<AppSelect
						label="Client *"
						v-model="form.client"
						:options="clientOptions"
						:error="fieldError('client')"
					/>
					<AppTextInput
						label="Project type"
						v-model="form.project_type"
						placeholder="e.g. Website build"
					/>
					<div class="two">
						<AppSelect
							label="Stage *"
							v-model="form.stage"
							:options="stageOptions"
							:error="fieldError('stage')"
						/>
						<AppTextInput
							label="Committed delivery"
							type="date"
							v-model="form.committed_date"
						/>
					</div>
					<div class="two">
						<AppTextInput label="Start date" type="date" v-model="form.start_date" />
						<AppTextInput
							label="Actual delivery"
							type="date"
							v-model="form.actual_delivery_date"
						/>
					</div>
					<label class="notes-field">
						<span>Description</span>
						<textarea
							v-model="form.description"
							rows="3"
							placeholder="What is this project about?"
						/>
					</label>
				</template>

				<template v-else-if="kind === 'Tool'">
					<AppTextInput
						label="Tool name *"
						v-model="form.tool_name"
						placeholder="e.g. Figma"
						:error="fieldError('tool_name')"
					/>
					<div class="two">
						<AppSelect
							label="Billing cycle *"
							v-model="form.billing_cycle"
							:options="billingOptions"
							:error="fieldError('billing_cycle')"
						/>
						<AppTextInput
							label="Current cost *"
							type="number"
							min="0"
							step="0.01"
							v-model.number="form.current_cost"
							:error="fieldError('current_cost')"
						/>
					</div>
					<AppTextInput label="Renewal date" type="date" v-model="form.renewal_date" />
				</template>

				<template v-else-if="kind === 'Deployment'">
					<AppTextInput
						label="Application name *"
						v-model="form.application_name"
						placeholder="e.g. Internal portal"
						:error="fieldError('application_name')"
					/>
					<AppSelect
						label="Project (optional)"
						v-model="form.project"
						:options="projectOptions"
					/>
					<div class="two">
						<AppTextInput
							label="Hosting platform *"
							v-model="form.hosting_platform"
							placeholder="e.g. Vercel"
							:error="fieldError('hosting_platform')"
						/>
						<AppTextInput
							label="URL *"
							v-model="form.url"
							placeholder="https://app.example.com"
							:error="fieldError('url')"
						/>
					</div>
					<div class="two">
						<AppSelect
							label="Status *"
							v-model="form.status"
							:options="deploymentStatusOptions"
							:error="fieldError('status')"
						/>
						<AppTextInput
							label="Last deployed"
							type="datetime-local"
							v-model="form.last_deployed"
						/>
					</div>
					<AppTextInput
						label="Last checked"
						type="datetime-local"
						v-model="form.last_checked"
					/>
					<div class="two">
						<AppTextInput
							label="API key"
							type="password"
							v-model="form.api_key"
							:placeholder="credentialPlaceholder('api_key')"
						/>
						<AppTextInput
							label="API token"
							type="password"
							v-model="form.api_token"
							:placeholder="credentialPlaceholder('api_token')"
						/>
					</div>
					<label class="notes-field">
						<span>Deployment details</span>
						<textarea
							v-model="form.deployment_details"
							rows="3"
							placeholder="Notes about the deployment, environment, or release."
						/>
					</label>
				</template>

				<template v-else>
					<AppSelect
						label="Client *"
						v-model="form.client"
						:options="clientOptions"
						:error="fieldError('client')"
					/>
					<div class="two">
						<AppTextInput
							label="Contact date *"
							type="date"
							v-model="form.contact_date"
							:error="fieldError('contact_date')"
						/>
						<AppSelect
							label="Channel *"
							v-model="form.channel"
							:options="channelOptions"
							:error="fieldError('channel')"
						/>
					</div>
					<label class="notes-field">
						<span>Notes</span>
						<textarea v-model="form.notes" rows="4" placeholder="What was discussed?" />
					</label>
				</template>

				<div v-if="activeRes.error" class="error-msg" role="alert">
					<AlertCircleIcon aria-hidden="true" />
					<span>{{ errorText }}</span>
				</div>
				<div v-else-if="showRequired" class="error-msg" role="alert">
					<AlertCircleIcon aria-hidden="true" />
					<span>{{ requiredMessage }}</span>
				</div>
			</div>
		</template>
		<template #actions>
			<AppButton
				variant="solid"
				theme="gray"
				class="w-full"
				:disabled="activeRes.loading"
				:loading="activeRes.loading"
				@click="submit"
			>
				{{ editName ? 'Save Changes' : 'Save' }}
			</AppButton>
		</template>
	</Dialog>
</template>

<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { Dialog, createResource, call } from 'frappe-ui'
import AppTextInput from '@/components/ui/AppTextInput.vue'
import AppSelect from '@/components/ui/AppSelect.vue'
import AppButton from '@/components/ui/AppButton.vue'
import AlertCircleIcon from '~icons/lucide/alert-circle'
import { formatLocalDate } from '@/utils/dateRange'

const props = defineProps({
	modelValue: Boolean,
	kind: { type: String, default: 'Project' },
	editName: { type: String, default: null },
})
const emit = defineEmits(['update:modelValue', 'created'])

const DOCTYPES = {
	Project: 'Project',
	Deployment: 'Deployment',
	Tool: 'Tool Subscription',
	Engagement: 'Client Engagement Log',
}
const LABELS = {
	Project: 'Project',
	Deployment: 'Deployment',
	Tool: 'Tool',
	Engagement: 'Engagement Log',
}
const doctype = computed(() => DOCTYPES[props.kind] || 'Project')
const label = computed(() => LABELS[props.kind] || 'record')

const show = ref(props.modelValue)
watch(
	() => props.modelValue,
	(value) => (show.value = value)
)
watch(show, async (value) => {
	emit('update:modelValue', value)
	if (!value) return
	Object.assign(form, blank())
	attempted.value = false
	loaded.value = null
	credentialsConfigured.value = { api_key: false, api_token: false }
	if (props.editName) await loadForEdit()
})

const stageOptions = ['Not started', 'Kickoff', 'Development', 'Testing', 'Deployed'].map(
	(value) => ({
		label: value,
		value,
	})
)
const billingOptions = ['Monthly', 'Annual'].map((value) => ({ label: value, value }))
const channelOptions = ['Email', 'Call', 'Meeting', 'Chat'].map((value) => ({
	label: value,
	value,
}))
const deploymentStatusOptions = ['Live', 'Maintenance', 'Down', 'Inactive'].map((value) => ({
	label: value,
	value,
}))

const contracts = createResource({
	url: 'frappe.client.get_list',
	params: {
		doctype: 'Service Contract',
		fields: ['name', 'client', 'deal'],
		limit_page_length: 500,
		order_by: 'modified desc',
	},
	auto: true,
})
const deals = createResource({
	url: 'frappe.client.get_list',
	params: { doctype: 'Deal', fields: ['name', 'deal_title'], limit_page_length: 500 },
	auto: true,
})
const clients = createResource({
	url: 'frappe.client.get_list',
	params: {
		doctype: 'Client',
		fields: ['name', 'client_name'],
		limit_page_length: 500,
		order_by: 'client_name asc',
	},
	auto: true,
})
const projects = createResource({
	url: 'frappe.client.get_list',
	params: {
		doctype: 'Project',
		fields: ['name', 'project_name'],
		limit_page_length: 500,
		order_by: 'project_name asc',
	},
	auto: true,
})

const contractOptions = computed(() => [
	{ label: 'Select contract', value: '' },
	...(contracts.data || []).map((contract) => {
		const deal = (deals.data || []).find((row) => row.name === contract.deal)
		return {
			label: `${deal?.deal_title || contract.deal || contract.name}${
				contract.client ? ' · ' + contract.client : ''
			}`,
			value: contract.name,
		}
	}),
])
const clientOptions = computed(() => [
	{ label: 'Select client', value: '' },
	...(clients.data || []).map((client) => ({
		label: client.client_name || client.name,
		value: client.name,
	})),
])
const projectOptions = computed(() => [
	{ label: 'No linked project', value: '' },
	...(projects.data || []).map((project) => ({
		label: project.project_name || project.name,
		value: project.name,
	})),
])

function blank() {
	const today = formatLocalDate(new Date())
	if (props.kind === 'Deployment') {
		return {
			application_name: '',
			project: '',
			hosting_platform: '',
			url: '',
			status: 'Live',
			deployment_details: '',
			last_deployed: '',
			last_checked: '',
			api_key: '',
			api_token: '',
		}
	}
	if (props.kind === 'Tool') {
		return {
			tool_name: '',
			billing_cycle: 'Monthly',
			current_cost: 0,
			renewal_date: '',
		}
	}
	if (props.kind === 'Engagement') {
		return { client: '', contact_date: today, channel: 'Email', notes: '' }
	}
	return {
		project_name: '',
		contract: '',
		client: '',
		project_type: '',
		description: '',
		stage: 'Not started',
		start_date: '',
		committed_date: '',
		actual_delivery_date: '',
	}
}
const form = reactive(blank())
const attempted = ref(false)

watch(
	() => form.contract,
	(contract) => {
		if (!contract) return
		const row = (contracts.data || []).find((item) => item.name === contract)
		if (row?.client) form.client = row.client
	}
)

const valid = computed(() => {
	if (props.kind === 'Project') {
		return !!form.project_name.trim() && !!form.client && !!form.stage
	}
	if (props.kind === 'Deployment') {
		return (
			!!form.application_name.trim() &&
			!!form.hosting_platform.trim() &&
			!!form.url.trim() &&
			!!form.status
		)
	}
	if (props.kind === 'Tool') {
		return !!form.tool_name.trim() && !!form.billing_cycle && Number(form.current_cost) >= 0
	}
	return !!form.client && !!form.contact_date && !!form.channel
})

const REQUIRED_BY_KIND = {
	Project: ['project_name', 'client', 'stage'],
	Deployment: ['application_name', 'hosting_platform', 'url', 'status'],
	Tool: ['tool_name', 'billing_cycle', 'current_cost'],
	Engagement: ['client', 'contact_date', 'channel'],
}
const REQUIRED_LABELS = {
	Project: 'project',
	Deployment: 'deployment',
	Tool: 'tool',
	Engagement: 'engagement log',
}
const showRequired = computed(() => attempted.value && !valid.value)
const requiredMessage = computed(
	() => `Please complete all required ${REQUIRED_LABELS[props.kind] || 'record'} details.`
)

function fieldError(fieldname) {
	if (!attempted.value) return ''
	if (!(REQUIRED_BY_KIND[props.kind] || []).includes(fieldname)) return ''
	const value = form[fieldname]
	return value === '' || value === null || value === undefined ? 'Required' : ''
}

const createDoc = createResource({ url: 'frappe.client.insert', method: 'POST' })
const saveDoc = createResource({ url: 'frappe.client.save', method: 'POST' })
const activeRes = computed(() => (props.editName ? saveDoc : createDoc))
const loaded = ref(null)
const credentialsConfigured = ref({ api_key: false, api_token: false })
const errorText = computed(() =>
	String(activeRes.value.error?.messages?.[0] || 'Something went wrong').replace(/<[^>]+>/g, '')
)

function credentialPlaceholder(fieldname) {
	return credentialsConfigured.value[fieldname] ? 'Leave blank to keep existing' : 'Optional'
}

function toDateTimeInput(value) {
	if (!value) return ''
	const [datePart, timePart = '00:00:00'] = String(value).split(/[ T]/)
	return `${datePart}T${timePart.slice(0, 5)}`
}

function toDbDateTime(value) {
	if (!value) return null
	const [datePart, timePart = '00:00'] = String(value).split('T')
	const normalizedTime = timePart.length === 5 ? `${timePart}:00` : timePart
	return `${datePart} ${normalizedTime}`
}

async function loadForEdit() {
	try {
		let doc
		if (props.kind === 'Deployment') {
			doc = await call(
				'my_custom_app.operations.doctype.deployment.deployment.get_deployment',
				{
					name: props.editName,
				}
			)
		} else {
			doc = await call('frappe.client.get', {
				doctype: doctype.value,
				name: props.editName,
			})
		}
		loaded.value = doc
		if (props.kind === 'Project') {
			Object.assign(form, {
				project_name: doc.project_name || '',
				contract: doc.contract || '',
				client: doc.client || '',
				project_type: doc.project_type || '',
				description: doc.description || '',
				stage: doc.stage || 'Not started',
				start_date: doc.start_date || '',
				committed_date: doc.committed_date || '',
				actual_delivery_date: doc.actual_delivery_date || '',
			})
		} else if (props.kind === 'Deployment') {
			credentialsConfigured.value = {
				api_key: Boolean(doc.has_api_key),
				api_token: Boolean(doc.has_api_token),
			}
			delete doc.has_api_key
			delete doc.has_api_token
			Object.assign(form, {
				application_name: doc.application_name || '',
				project: doc.project || '',
				hosting_platform: doc.hosting_platform || '',
				url: doc.url || '',
				status: doc.status || 'Live',
				deployment_details: doc.deployment_details || '',
				last_deployed: toDateTimeInput(doc.last_deployed),
				last_checked: toDateTimeInput(doc.last_checked),
				api_key: '',
				api_token: '',
			})
		} else if (props.kind === 'Tool') {
			Object.assign(form, {
				tool_name: doc.tool_name || '',
				billing_cycle: doc.billing_cycle || 'Monthly',
				current_cost: Number(doc.current_cost || 0),
				renewal_date: doc.renewal_date || '',
			})
		} else {
			Object.assign(form, {
				client: doc.client || '',
				contact_date: doc.contact_date || '',
				channel: doc.channel || 'Email',
				notes: doc.notes || '',
			})
		}
	} catch (error) {
		saveDoc.error = error
	}
}

function submit() {
	if (!valid.value) {
		attempted.value = true
		return
	}
	const editing = !!props.editName
	if (editing && !loaded.value) return
	const doc = editing ? { ...loaded.value } : { doctype: doctype.value }
	const credentialFields = props.kind === 'Deployment' ? ['api_key', 'api_token'] : []
	for (const [key, value] of Object.entries(form)) {
		if (credentialFields.includes(key) && !value) continue
		if (editing) doc[key] = value === '' ? null : value
		else if (value !== '' && value !== null) doc[key] = value
	}
	if (props.kind === 'Tool') doc.current_cost = Number(form.current_cost) || 0
	if (props.kind === 'Deployment') {
		doc.last_deployed = toDbDateTime(form.last_deployed)
		doc.last_checked = toDbDateTime(form.last_checked)
	}
	;(editing ? saveDoc : createDoc).submit(
		{ doc },
		{
			onSuccess: (saved) => {
				emit('created', saved)
				show.value = false
			},
		}
	)
}
</script>

<style scoped>
.form-grid {
	display: flex;
	flex-direction: column;
	gap: var(--space-3);
}
.two {
	display: grid;
	grid-template-columns: 1fr 1fr;
	gap: var(--space-3);
}
.notes-field {
	display: flex;
	flex-direction: column;
	gap: var(--space-1);
	font-size: var(--fs-xs);
	font-weight: 500;
	color: var(--color-gray-600);
}
.notes-field textarea {
	border: 1px solid var(--color-gray-200);
	border-radius: var(--radius-md);
	padding: var(--space-2) var(--space-3);
	font: inherit;
	color: var(--color-gray-900);
	resize: vertical;
}
.notes-field textarea:focus {
	outline: 2px solid var(--color-amber-300);
	outline-offset: 1px;
}
.error-msg {
	display: flex;
	align-items: flex-start;
	gap: var(--space-2);
	color: var(--color-red-600);
	font-size: var(--fs-sm);
}
.error-msg svg {
	width: 16px;
	height: 16px;
	flex: none;
	margin-top: 2px;
}
.w-full {
	width: 100%;
}
@media (max-width: 640px) {
	.two {
		grid-template-columns: 1fr;
	}
}
</style>
