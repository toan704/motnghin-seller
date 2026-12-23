(function () {
  const T = [
    ['Tiếp nhận', [
      ['Đang kiểm tra', 'Chúng tôi đang kiểm tra đơn {ma}, có kết quả sẽ báo ngay tại đây.'],
      ['Hẹn trong ngày', 'Yêu cầu của {ten} sẽ được xử lý trong hôm nay.'],
      ['Xin lỗi chờ lâu', 'Xin lỗi {ten} vì đã chờ lâu. Đơn {ma} đang được ưu tiên xử lý.'],
    ]],
    ['Cần thêm thông tin', [
      ['Gửi ảnh lỗi', '{ten} gửi giúp ảnh chụp màn hình thông báo lỗi nhé.'],
      ['Tài khoản nào lỗi', '{ten} cho biết tài khoản nào trong đơn {ma} đang bị lỗi nhé.'],
      ['Đã đổi thông tin chưa', '{ten} đã đổi mật khẩu hoặc email của tài khoản này chưa?'],
    ]],
    ['Hướng dẫn', [
      ['Đăng nhập lại', '{ten} thử đăng nhập bằng tab ẩn danh, dán đúng tài khoản và mật khẩu, không thừa khoảng trắng.'],
      ['Tắt VPN', '{ten} tắt VPN hoặc đổi mạng rồi đăng nhập lại nhé.'],
      ['Chờ 15 phút', 'Tài khoản bị khóa tạm do đăng nhập nhiều lần. {ten} chờ 15 phút rồi thử lại nhé.'],
      ['Xem tài khoản', '{ten} mở Lịch sử, bấm vào đơn {ma} để xem tài khoản.'],
    ]],
    ['Kết quả', [
      ['Đã đổi mới', 'Sản phẩm mới đã được giao. {ten} mở Lịch sử để nhận và kiểm tra giúp nhé.'],
      ['Đã hoàn tiền', 'Tiền của đơn {ma} đã được hoàn vào ví. {ten} kiểm tra số dư nhé.'],
      ['Hết hàng để đổi', '{sp} đang hết hàng để đổi. {ten} muốn chờ hàng về hay hoàn tiền vào ví?'],
      ['Đang hoạt động tốt', 'Tài khoản đang hoạt động bình thường. {ten} thử lại rồi báo kết quả nhé.'],
    ]],
    ['Từ chối', [
      ['Hết bảo hành', 'Đơn {ma} đã hết hạn bảo hành nên chưa thể đổi hoặc hoàn tiền. Mong {ten} thông cảm.'],
      ['Đã đổi thông tin', 'Thông tin tài khoản đã bị thay đổi sau khi giao nên không thuộc phạm vi bảo hành.'],
    ]],
    ['Kết thúc', [
      ['Đã ổn chưa', '{ten} kiểm tra giúp đã dùng ổn chưa nhé?'],
      ['Hoàn tất', 'Yêu cầu đã xử lý xong. Cảm ơn {ten} đã sử dụng dịch vụ.'],
    ]],
  ];
  window.SUP_TPL = T;
  window.supTplFill = function (s, c) {
    const nm = (c && (c.name || '').split(' ').slice(-1)[0]) || 'bạn';
    const r = s.replace(/\{ten\}/g, nm).replace(/\{ma\}/g, (c && c.order) || '').replace(/\{sp\}/g, (c && c.product_name) || 'Sản phẩm');
    return r.charAt(0).toUpperCase() + r.slice(1).replace(/([.?] )bạn/g, '$1Bạn');
  };
})();
