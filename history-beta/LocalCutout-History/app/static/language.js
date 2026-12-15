try {
 if(location.pathname==='/' && localStorage.getItem('lc-language')==='zh')location.replace('/static/index-zh.html');
} catch(e){}