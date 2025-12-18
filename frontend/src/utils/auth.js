// 检查用户是否已经认证
export const isAuthenticated = () => {
  const token = localStorage.getItem('token');
  return !!token;
};

// 保存认证令牌
export const setToken = (token) => {
  localStorage.setItem('token', token);
};

// 获取认证令牌
export const getToken = () => {
  return localStorage.getItem('token');
};

// 登出
export const logout = () => {
  localStorage.removeItem('token');
  localStorage.removeItem('user');
};

// 保存用户信息
export const setUser = (user) => {
  localStorage.setItem('user', JSON.stringify(user));
};

// 获取用户信息
export const getUser = () => {
  const userStr = localStorage.getItem('user');
  if (!userStr) return null;
  try {
    return JSON.parse(userStr);
  } catch (e) {
    // 解析失败，自动清除损坏数据
    localStorage.removeItem('user');
    return null;
  }
}; 