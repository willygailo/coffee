function getCSRFToken() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute('content') : '';
}

function addCSRFHeaders(headers) {
    const token = getCSRFToken();
    if (token) {
        headers['X-CSRFToken'] = token;
    }
    return headers;
}

document.addEventListener('DOMContentLoaded', function() {
    const setupPasswordToggles = () => {
        document.querySelectorAll('[data-password-toggle]').forEach((button) => {
            const inputId = button.getAttribute('aria-controls');
            const input = inputId
                ? document.getElementById(inputId)
                : button.closest('.input-group')?.querySelector('input');
            const icon = button.querySelector('i');

            if (!input) {
                return;
            }

            const syncPasswordToggle = () => {
                const isVisible = input.type === 'text';
                button.setAttribute('aria-label', isVisible ? 'Hide password' : 'Show password');
                button.setAttribute('aria-pressed', isVisible ? 'true' : 'false');
                button.title = isVisible ? 'Hide password' : 'Show password';

                if (icon) {
                    icon.classList.toggle('fa-eye', !isVisible);
                    icon.classList.toggle('fa-eye-slash', isVisible);
                }
            };

            syncPasswordToggle();
            button.closest('.input-group')?.classList.add('password-input-group');

            button.addEventListener('click', () => {
                input.type = input.type === 'password' ? 'text' : 'password';
                syncPasswordToggle();
                input.focus({ preventScroll: true });
            });
        });
    };

    setupPasswordToggles();

    const clampQuantity = (input) => {
        const min = Number.parseInt(input.min || '1', 10);
        const max = Number.parseInt(input.max || '99', 10);
        let value = Number.parseInt(input.value, 10);
        if (Number.isNaN(value)) {
            value = min;
        }
        value = Math.max(min, Math.min(max, value));
        input.value = String(value);
        return value;
    };

    document.querySelectorAll('.quantity-stepper').forEach((stepper) => {
        const input = stepper.querySelector('.quantity-input');
        if (!input) {
            return;
        }

        input.addEventListener('blur', () => {
            clampQuantity(input);
        });

        stepper.querySelectorAll('.quantity-step-btn').forEach((button) => {
            button.addEventListener('click', () => {
                const step = Number.parseInt(button.dataset.step || '0', 10);
                const currentValue = clampQuantity(input);
                input.value = String(currentValue + step);
                clampQuantity(input);
            });
        });
    });

    const ensureCartToastContainer = () => {
        let container = document.getElementById('cartToastContainer');
        if (!container) {
            container = document.createElement('div');
            container.id = 'cartToastContainer';
            container.className = 'cart-toast-container';
            document.body.appendChild(container);
        }
        return container;
    };

    const showCartToast = (message, options = {}) => {
        const container = ensureCartToastContainer();
        const toast = document.createElement('div');
        toast.className = `cart-toast ${options.error ? 'cart-toast-error' : ''}`.trim();

        const messageEl = document.createElement('div');
        messageEl.className = 'cart-toast-message';
        messageEl.textContent = message;
        toast.appendChild(messageEl);

        const actions = document.createElement('div');
        actions.className = 'cart-toast-actions';

        if (options.cartUrl && !options.error) {
            const viewCartBtn = document.createElement('a');
            viewCartBtn.href = options.cartUrl;
            viewCartBtn.className = 'btn btn-primary btn-sm';
            viewCartBtn.textContent = 'View Cart';
            actions.appendChild(viewCartBtn);
        }

        const closeBtn = document.createElement('button');
        closeBtn.type = 'button';
        closeBtn.className = 'btn btn-outline btn-sm';
        closeBtn.textContent = 'Close';
        closeBtn.addEventListener('click', () => toast.remove());
        actions.appendChild(closeBtn);

        toast.appendChild(actions);
        container.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 5000);
    };

    const addToCartForms = document.querySelectorAll('form[data-add-to-cart="true"]');
    addToCartForms.forEach((form) => {
        form.addEventListener('submit', async (event) => {
            event.preventDefault();

            const submitBtn = form.querySelector('button[type="submit"]');
            const originalBtnHtml = submitBtn ? submitBtn.innerHTML : '';
            if (submitBtn) {
                submitBtn.disabled = true;
                submitBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...';
            }

            try {
                const response = await fetch(form.action, {
                    method: 'POST',
                    body: new FormData(form),
                    headers: addCSRFHeaders({
                        'X-Requested-With': 'XMLHttpRequest',
                    }),
                });

                const data = await response.json();
                if (!response.ok || !data.success) {
                    throw new Error(data.error || 'Unable to add item to cart.');
                }

                const cartCount = document.getElementById('cartCount');
                if (cartCount && typeof data.cart_count !== 'undefined') {
                    cartCount.textContent = data.cart_count;
                } else {
                    updateCartCount();
                }

                const itemName = form.dataset.itemName || data.item_name || 'Item';
                showCartToast(`${itemName} added to cart.`, { cartUrl: data.cart_url });
            } catch (error) {
                showCartToast(error.message || 'Something went wrong while adding to cart.', { error: true });
            } finally {
                if (submitBtn) {
                    submitBtn.disabled = false;
                    submitBtn.innerHTML = originalBtnHtml;
                }
            }
        });
    });

    const globalBackButton = document.getElementById('globalBackButton');
    if (globalBackButton) {
        globalBackButton.addEventListener('click', () => {
            const fallbackUrl = globalBackButton.dataset.fallbackUrl || '/';
            if (window.history.length > 1) {
                window.history.back();
                return;
            }
            window.location.href = fallbackUrl;
        });
    }

    const navbarToggle = document.querySelector('.navbar-toggle');
    const navbarMenu = document.querySelector('.navbar-menu');
    
    if (navbarToggle && navbarMenu) {
        const closeNavbarMenu = () => {
            navbarMenu.classList.remove('active');
            navbarToggle.setAttribute('aria-expanded', 'false');
            document.body.classList.remove('nav-open');
        };

        navbarToggle.addEventListener('click', () => {
            navbarMenu.classList.toggle('active');
            const isActive = navbarMenu.classList.contains('active');
            navbarToggle.setAttribute('aria-expanded', isActive ? 'true' : 'false');
            document.body.classList.toggle('nav-open', isActive);
        });

        navbarMenu.querySelectorAll('a').forEach(link => {
            link.addEventListener('click', () => {
                closeNavbarMenu();
            });
        });

        document.addEventListener('click', (event) => {
            const clickedInsideMenu = navbarMenu.contains(event.target);
            const clickedToggle = navbarToggle.contains(event.target);
            if (!clickedInsideMenu && !clickedToggle && navbarMenu.classList.contains('active')) {
                closeNavbarMenu();
            }
        });

        window.addEventListener('resize', () => {
            if (window.innerWidth > 992) {
                closeNavbarMenu();
            }
        });
    }
    
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
    });
    
    const flashMessages = document.querySelector('.flash-messages');
    if (flashMessages) {
        const style = document.createElement('style');
        style.textContent = `
            @keyframes slideOut {
                to {
                    opacity: 0;
                    transform: translateX(100px);
                }
            }
        `;
        document.head.appendChild(style);
    }
});

function updateCartCount() {
    fetch('/api/cart', { headers: addCSRFHeaders({}) })
        .then(res => res.json())
        .then(data => {
            const cartCount = document.getElementById('cartCount');
            if (cartCount) {
                const count = data.items ? data.items.reduce((sum, item) => sum + item.quantity, 0) : 0;
                cartCount.textContent = count;
            }
        })
        .catch(console.error);
}
