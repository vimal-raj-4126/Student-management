
// Wait until page is fully loaded
document.addEventListener("DOMContentLoaded", () => {

    // GSAP availability check
    if (typeof gsap !== "undefined") {

        // Hero content entrance animation
        gsap.from(".hero-tag", {
            opacity: 0,
            y: 25,
            duration: 0.8,
            ease: "power3.out"
        });

        gsap.from(".hero-content h1", {
            opacity: 0,
            y: 45,
            duration: 1,
            delay: 0.2,
            ease: "power3.out"
        });

        gsap.from(".hero-content p", {
            opacity: 0,
            y: 25,
            duration: 0.8,
            delay: 0.4
        });

        gsap.from(".hero-buttons", {
            opacity: 0,
            y: 20,
            duration: 0.8,
            delay: 0.6
        });

        gsap.from(".hero-note", {
            opacity: 0,
            duration: 0.8,
            delay: 0.9
        });

        // Feature cards animation
        gsap.from(".feature-card", {
            opacity: 0,
            y: 45,
            duration: 0.8,
            stagger: 0.2,
            ease: "power3.out",
            scrollTrigger: {
                trigger: ".features-section",
                start: "top 85%"
            }
        });

        // Navbar entrance
        gsap.from(".custom-navbar", {
            opacity: 0,
            y: -20,
            duration: 0.8,
            ease: "power2.out"
        });
    }

});
