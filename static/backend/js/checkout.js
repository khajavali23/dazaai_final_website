// Opens the Razorpay window, then sends the result to our server.
const payButton = document.getElementById("pay-button");
const payForm = document.getElementById("pay-form");
const payError = document.getElementById("pay-error");
const payOptions = JSON.parse(document.getElementById("pay-options").textContent);

function showPayError(text) {
    payError.textContent = text;
    payError.hidden = false;
}

payButton.addEventListener("click", () => {
    payError.hidden = true;
    if (!window.Razorpay) {
        showPayError("The payment window did not open. Check your internet and load this page again.");
        return;
    }
    const checkout = new Razorpay({
        ...payOptions,
        handler(result) {
            payButton.disabled = true;
            payButton.textContent = "Checking your payment...";
            payForm.elements.razorpay_payment_id.value = result.razorpay_payment_id;
            payForm.elements.razorpay_signature.value = result.razorpay_signature;
            payForm.submit();
        },
    });
    checkout.on("payment.failed", (result) => {
        showPayError(`The payment did not work. ${result.error.description || ""}`);
    });
    checkout.open();
});
