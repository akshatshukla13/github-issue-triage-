export const KINDS = ['bug', 'feature', 'documentation', 'regression',
  'failing-test', 'cleanup', 'support', 'flake']

export const KIND_COLORS = {
  bug: '#e5534b', feature: '#2f81f7', documentation: '#a371f7',
  regression: '#d29922', 'failing-test': '#f778ba', cleanup: '#3fb950',
  support: '#58a6ff', flake: '#db6d28'
}

// Demo issues taken from the original notebook (section 9)
export const SAMPLE_ISSUES = [
  {
    label: 'Sidecar container bug (notebook demo)',
    title: '[SidecarContainers] Failed to get proper phase after the node reboot',
    body: 'What happened? If a pod has an init container with restartPolicy Always (sidecar), it may lose the pending phase after the node reboot and start the regular containers before initializing the init containers. What did you expect to happen? After the node reboot, the remaining pod should start from the pending phase and run the init containers one by one to initialize. How can we reproduce it? 1. Create and initialize the pod with an init container with Always container restart policy. 2. Restart the node.'
  },
  {
    label: 'kubeadm panic (notebook demo)',
    title: 'kubelet panic on arm64: kubeadm init failed',
    body: 'What happened? Running kubeadm init on an arm64 machine with Kubernetes fails and kubelet panics during init.'
  },
  {
    label: 'Feature request example',
    title: 'Add support for scheduling pods with custom resource quotas per namespace',
    body: 'Feature request: it would be useful to define custom resource quotas per namespace so teams can request scheduling with their own quota policy instead of the default one.'
  }
]
