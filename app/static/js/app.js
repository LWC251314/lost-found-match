/* 交互脚本 v2：移动端导航、消息关闭、二次确认、图片预览、字数统计、自动筛选 */
(function () {
  "use strict";

  // 1. 移动端导航展开/收起
  var navToggle = document.getElementById("nav-toggle");
  var mainNav = document.getElementById("main-nav");
  if (navToggle && mainNav) {
    navToggle.addEventListener("click", function () {
      mainNav.classList.toggle("open");
    });
  }

  // 2. 提示消息关闭与自动消失
  document.querySelectorAll(".flash").forEach(function (flash) {
    var close = flash.querySelector(".flash-close");
    if (close) {
      close.addEventListener("click", function () { flash.remove(); });
    }
    setTimeout(function () {
      flash.style.transition = "opacity .4s ease";
      flash.style.opacity = "0";
      setTimeout(function () { flash.remove(); }, 420);
    }, 6000);
  });

  // 3. 危险操作二次确认（表单提交与按钮点击）
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });
  document.querySelectorAll("button[data-confirm]").forEach(function (button) {
    button.addEventListener("click", function (event) {
      if (!window.confirm(button.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });

  // 4. 图片上传预览
  var input = document.getElementById("image-input");
  var preview = document.getElementById("image-preview");
  if (input && preview) {
    input.addEventListener("change", function () {
      var file = input.files && input.files[0];
      if (!file) { preview.innerHTML = ""; return; }
      if (file.size > 2 * 1024 * 1024) {
        preview.innerHTML = '<span class="field-error">图片大小不能超过 2MB</span>';
        input.value = "";
        return;
      }
      var reader = new FileReader();
      reader.onload = function (event) {
        preview.innerHTML = '<img src="' + event.target.result + '" alt="图片预览">';
      };
      reader.readAsDataURL(file);
    });
  }

  // 5. 文本域字数统计
  document.querySelectorAll("textarea[data-maxlength]").forEach(function (area) {
    var max = parseInt(area.getAttribute("data-maxlength"), 10);
    var counter = area.parentElement.querySelector(".char-counter");
    if (!counter) return;
    var update = function () { counter.textContent = area.value.length + " / " + max; };
    area.addEventListener("input", update);
    update();
  });

  // 6. 筛选下拉框变更后自动提交
  document.querySelectorAll("select.auto-submit").forEach(function (select) {
    select.addEventListener("change", function () {
      if (select.form) select.form.submit();
    });
  });
})();
