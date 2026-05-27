document.getElementById('downloadPdfBtn')?.addEventListener('click', () => {
  const activePane = document.querySelector('.tab-pane.show.active');
  if (!activePane) return;
  html2pdf().from(activePane).set({
    margin: 10,
    filename: 'department-timetable.pdf',
    html2canvas: { scale: 2 },
    jsPDF: { unit: 'mm', format: 'a4', orientation: 'landscape' }
  }).save();
});
