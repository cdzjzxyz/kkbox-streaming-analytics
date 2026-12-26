export const cityMapZh = {
  'City_1': '核心一区 (City 1)',
  'City_3': '城市三区 (City 3)',
  'City_4': '核心四区 (City 4)',
  'City_5': '核心五区 (City 5)',
  'City_6': '城市六区 (City 6)',
  'City_7': '城市七区 (City 7)',
  'City_8': '城市八区 (City 8)',
  'City_9': '城市九区 (City 9)',
  'City_10': '城市十区 (City 10)',
  'City_11': '城市十一区 (City 11)',
  'City_12': '城市十二区 (City 12)',
  'City_13': '核心十三区 (City 13)',
  'City_14': '城市十四区 (City 14)',
  'City_15': '核心十五区 (City 15)',
  'City_16': '城市十六区 (City 16)',
  'City_17': '城市十七区 (City 17)',
  'City_18': '城市十八区 (City 18)',
  'City_19': '城市十九区 (City 19)',
  'City_20': '城市二十区 (City 20)',
  'City_21': '城市二十一区 (City 21)',
  'City_22': '核心二十二区 (City 22)'
};

export const channelMapZh = {
  'Channel_9': '注册渠道 9 (主力)',
  'Channel_3': '注册渠道 3 (常规)',
  'Channel_7': '注册渠道 7 (高续费)',
  'Channel_4': '注册渠道 4 (导流)',
  'Channel_13': '注册渠道 13 (合作)'
};

export const subMapZh = {
  'Free/Trial': '免费/体验卡',
  'Monthly Standard': '标准月卡 (30天)',
  'Quarterly/Mid-Term': '季卡/中周期',
  'Semi-Annual': '半年卡 (180天)',
  'Annual VIP': '年卡 VIP (365天+)'
};

export const genderMapZh = {
  'male': '男',
  'female': '女'
};

export const statusMapZh = {
  'Active': '留存活跃',
  'Churned': '已流失'
};

export const riskMapZh = {
  'High': '高风险',
  'Medium': '中风险',
  'Low': '低风险'
};

export const likelihoodMapZh = {
  'High': '高意愿',
  'Medium': '中等意愿',
  'Low': '低意愿'
};

export const topCities = [
  'City_13', 'City_5', 'City_4', 'City_15', 'City_22',
  'City_6', 'City_1', 'City_14', 'City_12', 'City_9',
  'City_11', 'City_8', 'City_18', 'City_10', 'City_21'
];

export const allChannels = ['Channel_9', 'Channel_3', 'Channel_7', 'Channel_4', 'Channel_13'];

export const allSubTypes = ['Free/Trial', 'Monthly Standard', 'Quarterly/Mid-Term', 'Semi-Annual', 'Annual VIP'];

export function translateCity(name) {
  return cityMapZh[name] || name;
}

export function translateChannel(name) {
  return channelMapZh[name] || name;
}

export function translateSub(name) {
  return subMapZh[name] || name;
}

export function translateGender(name) {
  return genderMapZh[name] || name;
}

export function translateStatus(name) {
  return statusMapZh[name] || name;
}

export function translateRisk(name) {
  return riskMapZh[name] || name;
}

export function translateLikelihood(name) {
  return likelihoodMapZh[name] || name;
}

// Legacy aliases kept for smooth import compatibility
export const countryMapZh = cityMapZh;
export const translateCountry = translateCity;
