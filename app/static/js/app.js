/* 交互脚本 v1：图片上传预览 */
(function () {
  var input = document.getElementById("image-input");
  var preview = document.getElementById("image-preview");
  if (!input || !preview) return;
  input.addEventListener("change", function () {
    var file = input.files && input.files[0];
    if (!file) { preview.innerHTML = ""; return; }
    var reader = new FileReader();
    reader.onload = function (event) {
      preview.innerHTML = '<img src="' + event.target.result + '" alt="图片预览">';
    };
    reader.readAsDataURL(file);
  });
})();
