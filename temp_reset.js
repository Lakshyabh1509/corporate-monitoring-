
async function resetData() {
    if (!confirm('Are you sure you want to reset all data? This will delete existing loans and generate new synthetic data.')) return;

    try {
        const response = await fetch('/api/data/reset', { method: 'POST' });
        const result = await response.json();
        if (result.status === 'success') {
            alert('Data reset successfully!');
            window.location.reload();
        } else {
            alert('Error: ' + result.message);
        }
    } catch (error) {
        alert('Error resetting data');
    }
}
