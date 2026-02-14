const { createApp } = Vue

createApp({
    delimiters: ['[[', ']]'],
    data() {
        return {
            config: {},
            fileInfo: null,
            message: '',
            mediaFile: null,
            mediaPath: null,
            status: {
                is_running: false,
                is_paused: false,
                sent: 0,
                failed: 0,
                pending: 0,
                progress: 0,
                logs: [],
                current_contact: ''
            },
            settings: {
                minDelay: 6,
                maxDelay: 15,
                batchSize: 50,
                batchDelay: 5
            },
            availableColumns: ['phone_number', 'name'],
            templates: {},
            selectedTemplate: '',
            polling: null
        }
    },
    computed: {
        canStart() {
            return this.fileInfo && this.message && !this.status.is_running
        }
    },
    mounted() {
        this.loadConfig()
        this.fetchStatus()
        this.fetchTemplates()
        this.polling = setInterval(this.fetchStatus, 1000)
    },
    methods: {
        async loadConfig() {
            // In a real app we might fetch this from backend
            this.config = { licensed_to: "Demo Business" }
        },
        async fetchStatus() {
            try {
                const res = await axios.get('/api/status')
                this.status = res.data
            } catch (e) {
                console.error(e)
            }
        },
        async fetchTemplates() {
            try {
                const res = await axios.get('/api/templates')
                this.templates = res.data
            } catch (e) {
                console.error("Error fetching templates", e)
            }
        },
        async handleFileUpload(event) {
            const file = event.target.files[0]
            if (!file) return

            const formData = new FormData()
            formData.append('file', file)

            try {
                const res = await axios.post('/api/upload', formData)
                this.fileInfo = res.data
                this.availableColumns = res.data.columns
            } catch (e) {
                alert('Upload failed: ' + (e.response?.data?.error || e.message))
            }
        },
        handleDrop(e) {
            const file = e.dataTransfer.files[0];
            if (file) {
                const fakeEvent = { target: { files: [file] } }
                this.handleFileUpload(fakeEvent)
            }
        },
        async handleMediaUpload(event) {
            const file = event.target.files[0]
            if (!file) return

            const formData = new FormData()
            formData.append('file', file)

            try {
                const res = await axios.post('/api/upload-media', formData)
                this.mediaFile = file
                this.mediaPath = res.data.path
            } catch (e) {
                alert('Media upload failed')
            }
        },
        removeMedia() {
            this.mediaFile = null;
            this.mediaPath = null;
        },
        insertVariable(col) {
            // Vue refs usage for textarea cursor position
            const textarea = this.$refs.msgInput
            if (textarea) {
                const cursorPosition = textarea.selectionStart
                const textBefore = this.message.substring(0, cursorPosition)
                const textAfter = this.message.substring(cursorPosition, this.message.length)
                this.message = textBefore + `{${col}}` + textAfter
                this.$nextTick(() => textarea.focus())
            } else {
                this.message += `{${col}}`
            }
        },
        loadTemplate() {
            if (this.selectedTemplate && this.templates[this.selectedTemplate]) {
                this.message = this.templates[this.selectedTemplate]
            }
        },
        async saveTemplate() {
            const name = prompt("Enter template name:")
            if (name) {
                try {
                    await axios.post('/api/templates', { name, message: this.message })
                    this.fetchTemplates()
                    this.selectedTemplate = name
                } catch (e) {
                    alert('Failed to save template')
                }
            }
        },
        async startSending() {
            if (!this.canStart) return

            try {
                await axios.post('/api/start', {
                    message: this.message,
                    mediaPath: this.mediaPath,
                    ...this.settings
                })
            } catch (e) {
                alert(e.response?.data?.error || "Failed to start")
            }
        },
        async pauseSending() {
            await axios.post('/api/pause')
        },
        async resumeSending() {
            await axios.post('/api/resume')
        },
        async stopSending() {
            if (confirm("Are you sure you want to stop?")) {
                await axios.post('/api/stop')
            }
        },
        async retryFailed() {
            try {
                await axios.post('/api/retry-failed')
                alert("Failed contacts re-queued! Click START to send again.")
            } catch (e) {
                alert(e.response?.data?.error || "Failed to retry")
            }
        },
        async validateFile() {
            if (!this.fileInfo) return;
            // In a real flow, we might want to re-upload to a validate endpoint or just use the current file path if backend stored it.
            // But our upload endpoint already returned basic info. 
            // Let's assume user re-uploads for validation for simplicity or we extend upload to just return path.
            alert("Validation is performed automatically on upload. Invalid numbers are marked in the logs during the sending process.")
        }
    }
}).mount('#app')
