// Review URLs let Arthur compare the photo choices on the same page.
const photoOptions = new URLSearchParams(location.search);
if (photoOptions.get('portret') === 'grijs-bij-hover') {
  document.documentElement.dataset.portret = 'grijs-bij-hover';
}
if (photoOptions.get('dossierfoto') === '3579') {
  const jobPhoto = document.querySelector('.job-photo[data-alternate-src]');
  if (jobPhoto) jobPhoto.src = jobPhoto.dataset.alternateSrc;
}
if (photoOptions.get('vacaturebeeld') === 'uit') {
  document.querySelectorAll('.job-photo').forEach(photo => { photo.hidden = true; });
}
