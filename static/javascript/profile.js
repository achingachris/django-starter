// Profile picture upload (templates/account/components/profile_form.html), loaded by templates/account/profile.html.
// Choosing a file previews it and uploads it straight away. The upload URL and the translated status messages
// come from data-* attributes on #profile-picture, so this file holds no server values or English text.
(function () {
  'use strict';

  document.addEventListener('DOMContentLoaded', () => {
    const container = document.getElementById('profile-picture');
    const input = document.getElementById('profile-upload');
    const label = document.getElementById('profile-upload-label');
    if (!container || !input || !label) {
      return;
    }
    const text = container.dataset;

    // Build the status with DOM nodes and textContent so server text is never parsed as HTML.
    const setStatus = (iconClass, message, title) => {
      const wrapper = document.createElement('span');
      if (title) {
        wrapper.setAttribute('title', title);
      }
      const icon = document.createElement('i');
      icon.className = 'fa ' + iconClass + ' me-1';
      icon.setAttribute('aria-hidden', 'true');
      const status = document.createElement('span');
      status.textContent = message;
      wrapper.append(icon, status);
      label.replaceChildren(wrapper);
    };

    const showError = (message) => {
      setStatus('fa-times', text.failedText, message);
      label.classList.add('fg-danger');
    };

    // A 403 means the session or CSRF token is no longer valid; anything else is a generic failure.
    const genericError = (status) => (status === 403 ? text.sessionErrorText : text.errorText);

    const updatePreview = (file) => {
      const reader = new FileReader();
      reader.onload = (event) => {
        container.querySelectorAll('.avatar-img').forEach((avatar) => {
          avatar.setAttribute('src', event.target.result);
        });
      };
      reader.readAsDataURL(file);
    };

    const uploadImage = async (file) => {
      setStatus('fa-refresh', text.uploadingText);
      label.classList.remove('fg-danger', 'fg-success');
      const formData = new FormData();
      formData.append('avatar', file);
      formData.append('csrfmiddlewaretoken', SiteJS.getCsrfToken());
      let response;
      try {
        response = await fetch(text.uploadUrl, { method: 'POST', body: formData, credentials: 'same-origin' });
      } catch (error) {
        console.warn('Profile picture upload failed:', error);
        showError(genericError());
        return;
      }
      if (response.redirected) {
        // An unauthenticated POST is redirected to the login page (200): don't treat it as a success.
        showError(genericError(403));
        return;
      }
      if (response.ok) {
        setStatus('fa-check', await response.text());
        label.classList.add('fg-success');
        return;
      }
      // Validation errors come back as JSON; a 403/500 is an HTML page that won't parse.
      try {
        const errorResponse = await response.json();
        showError(errorResponse.errors || genericError(response.status));
      } catch {
        showError(genericError(response.status));
      }
    };

    input.addEventListener('change', () => {
      const file = input.files[0];
      if (file) {
        updatePreview(file);
        uploadImage(file);
      }
    });
  });
})();
