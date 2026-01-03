let menu = document.querySelector("#menu-btn");
let navbar = document.querySelector(".navbar");

addEventListener("onclick", (event) => {});

menu.onclick = () => {
  menu.classList.toggle("fa-times");
  navbar.classList.toggle("active");
};

addEventListener("scroll", (event) => {});

window.onscroll = (event) => {
  menu.classList.remove("fa-times");
  navbar.classList.remove("active");
};
function openNav() {
  document.getElementById("mysidenav").style.width = "50px";
}

function closeNav() {
  document.getElementById("mysidenav").style.width = "100px";
}
