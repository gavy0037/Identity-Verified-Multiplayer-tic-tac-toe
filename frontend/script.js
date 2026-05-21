const video = document.getElementById("video")
const canvas = document.getElementById("canvas")
const captureButton = document.getElementById("capture_image")

navigator.mediaDevices.getUserMedia({video:true}).then(stream => {
    video.srcObject = stream;
})
.catch(err => {
    UI.alert("camera access denied.")
})


// This can be changed to like stay still for 5 minutes

captureButton.addEventListener('click', () => {
    const ctx = canvas.getContext('2d');
    // Draw the current video frame onto the canvas
    ctx.drawImage(video, 0, 0, 700, 525);

    canvas.toBlob((blob) => {
        let url = "/login"; // Relative URL — same origin, no CORS issues
        let newform = new FormData();

        // Consistent with your previous naming: "image" label
        newform.append("image", blob, "imageName");

        fetch(url,{
            method: "POST",
            body: newform,
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === "success") {
                sessionStorage.setItem("user_uid", data.uid);
                sessionStorage.setItem("user_name", data.name);

                // Redirect to the Lobby page automatically
                window.location.href = "lobby.html"; 
            } else {
                // FAILURE:
                UI.alert("Access Denied: We couldn't find your face in the student database.");

                // Clear the canvas so the "failed" snapshot disappears
                const ctxClear = canvas.getContext('2d');
                ctxClear.clearRect(0, 0, canvas.width, canvas.height);
                
                console.log("Canvas cleared for retry.");
            }
        })
        .catch(error => {
            console.error("Error:", error);
            UI.alert("Something went wrong with the server connection.");
        });
    });
});

// now convert to binary