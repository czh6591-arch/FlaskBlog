let initialSpendTime = 0;

if (visitorID != null) {
  setInterval(() => {
    initialSpendTime += 5;

    const data = {
      visitorID: visitorID,
      spendTime: initialSpendTime,
    };

    fetch("/api/v1/timeSpendsDuration", {
      method: "POST",
      headers: { "X-CSRFToken": csrfToken, "Content-Type": "application/json" },
      body: JSON.stringify(data),
      keepalive: true,
    });
  }, 5000);
}

document.addEventListener("DOMContentLoaded", function () {
  const likeButton = document.getElementById("likeButton");
  const likeCountElement = document.getElementById("likeCount");

  if (likeButton && likeCountElement) {
    likeButton.addEventListener("click", async function () {
      try {
        const response = await fetch("/api/v1/like", {
          method: "POST",
          headers: {
            "X-CSRFToken": csrfToken,
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ postID: postID }),
        });

        const result = await response.json();

        if (response.ok) {
          isLiked = result.isLiked;
          likeCount = result.likeCount;

          updateLikeButtonUI(likeButton, likeCountElement);

          if (result.earnedPoint) {
            showPointNotification();
          }
        } else {
          console.error("Like toggle failed:", result.message);
        }
      } catch (error) {
        console.error("Error toggling like:", error);
      }
    });
  }
});

function updateLikeButtonUI(likeButton, likeCountElement) {
  const likeIcon = likeButton.querySelector("i");
  likeCountElement.textContent = likeCount;

  if (isLiked) {
    likeIcon.classList.remove("ti-heart");
    likeIcon.classList.add("ti-heart-filled");
    likeButton.classList.add("text-rose-500");
  } else {
    likeIcon.classList.remove("ti-heart-filled");
    likeIcon.classList.add("ti-heart");
    likeButton.classList.remove("text-rose-500");
  }
}

function showPointNotification() {
  const notification = document.createElement("div");
  notification.className =
    "fixed top-4 right-4 bg-green-500 text-white px-4 py-2 rounded-lg shadow-lg z-50 animate-pulse";
  notification.textContent =
    (typeof translations !== "undefined" && translations.earnedPoint) ||
    "+1 积分";
  document.body.appendChild(notification);

  setTimeout(() => {
    notification.style.transition = "opacity 0.5s";
    notification.style.opacity = "0";
    setTimeout(() => {
      notification.remove();
    }, 500);
  }, 2000);
}
