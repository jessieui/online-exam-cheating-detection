function sendViolation(type, severity, confidence = 100) {

    fetch("/student/violation", {

        method: "POST",

        headers: {
            "Content-Type": "application/json"
        },

        body: JSON.stringify({

            attempt_id: ATTEMPT_ID,

            violation_type: type,

            severity: severity,

            confidence: confidence

        })

    })
    .then(response => response.json())
    .then(data => {

        console.log(
            "Violation:",
            data
        );

    })
    .catch(error => {

        console.error(
            "Violation error:",
            error
        );

    });
}


// CTRL + C
document.addEventListener(
    "keydown",
    function(event) {

        if (
            event.ctrlKey &&
            event.key.toLowerCase() === "c"
        ) {

            sendViolation(
                "CTRL_C",
                "MEDIUM"
            );

            event.preventDefault();

        }


        // CTRL + V
        if (
            event.ctrlKey &&
            event.key.toLowerCase() === "v"
        ) {

            sendViolation(
                "CTRL_V",
                "HIGH"
            );

            event.preventDefault();

        }

    }
);