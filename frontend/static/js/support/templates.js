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
    ['Thiếu ngày', [
      ['Lệch vài giờ', 'Thời hạn gói tính từ lúc kích hoạt nên có thể lệch vài giờ so với giờ mua. Mong {ten} thông cảm. Nếu cần dùng tiếp ngay, {ten} báo để chúng tôi ưu tiên giao gói mới.'],
      ['Thiếu 1, 2 ngày', '{sp} kết thúc sớm hơn dự kiến, chúng tôi xin lỗi {ten}. Chúng tôi hoàn đúng số ngày còn thiếu vào ví, dùng mua tiếp được ngay.'],
      ['Thiếu nhiều ngày', 'Gói của {ten} còn thiếu nhiều ngày. {ten} chọn giúp: đổi tài khoản mới dùng nốt số ngày còn lại, hoặc hoàn tiền theo số ngày chưa dùng.'],
      ['Đang kiểm tra hạn', 'Chúng tôi đang kiểm tra thời hạn gói của đơn {ma}. Nếu thiếu ngày sẽ hoàn đúng phần thiếu, có kết quả trong hôm nay.'],
    ]],
    ['Chờ hàng', [
      ['Đang chuẩn bị', 'Đơn {ma} đang được chuẩn bị và sẽ giao đủ một lần. Quá giờ hẹn hệ thống tự hoàn đủ tiền vào ví, {ten} yên tâm nhé.'],
      ['Khách muốn hủy', 'Đơn {ma} đang được lấy hàng riêng cho {ten} nên không hủy giữa chừng được. Quá giờ hẹn mà chưa đủ hàng, toàn bộ tiền tự về ví.'],
    ]],
    ['Cần kiểm tra kỹ', [
      ['Xin video', 'Để xử lý đúng, {ten} quay giúp đoạn video đăng nhập từ đầu, thấy rõ tài khoản, thông báo lỗi và ngày giờ nhé.'],
      ['Đăng nhập nơi khác', 'Tài khoản đang có thiết bị khác đăng nhập. {ten} đã chia sẻ tài khoản này cho ai chưa?'],
      ['Đã hỗ trợ trước đó', 'Đơn {ma} đã được hỗ trợ một lần. {ten} cho biết lỗi lần này khác lần trước ở điểm nào nhé.'],
    ]],
    ['Hướng dẫn', [
      ['Gửi địa chỉ web', '{ten} vào {web} để xem đơn và gửi yêu cầu nhé.'],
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
    ['Nhắn nguồn', [
      ['Đòi bù ngày', 'Chào bạn, đơn {ext} mua {sp} bị hết hạn sớm, thiếu ngày so với gói. Nhờ bạn kiểm tra và bù ngày hoặc hoàn phần thiếu giúp.'],
      ['Đổi tài khoản lỗi', 'Chào bạn, đơn {ext} mua {sp} không đăng nhập được ({tk}). Nhờ bạn đổi tài khoản khác giúp.'],
      ['Xin hoàn tiền', 'Chào bạn, đơn {ext} mua {sp} lỗi và không còn hàng đổi. Nhờ bạn hoàn tiền vào ví giúp.'],
    ], 1],
  ];
  window.SUP_TPL = T;
  window.supTplFill = function (s, c) {
    s = window.T ? window.T(s) : s; const nm = (c && (c.name || '').split(' ').slice(-1)[0]) || (window.LANG && LANG() !== 'vi' ? (LANG() === 'th' ? 'คุณลูกค้า' : 'dear customer') : 'bạn');
    const r = s.replace(/\{ten\}/g, nm).replace(/\{ma\}/g, (c && c.order) || '').replace(/\{ext\}/g, (c && c.adm && c.adm.ext) || (c && c.order) || '').replace(/\{tk\}/g, (c && c.ctx && c.ctx.acc) || '').replace(/\{web\}/g, SITE()).replace(/\{sp\}/g, (c && c.product_name) || 'Sản phẩm');
    return r.charAt(0).toUpperCase() + r.slice(1).replace(/([.?] )bạn/g, '$1Bạn');
  };
})();
