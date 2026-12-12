(function(){
  var cache = null;
  function loadIndex(cb){
    if(cache) return cb(cache);
    fetch('/search-index.json').then(function(r){return r.json();}).then(function(d){cache=d;cb(d);}).catch(function(){cb([]);});
  }
  function renderResults(container, q, items){
    var ql = q.trim().toLowerCase();
    var hits = ql ? items.filter(function(it){
      return (it.title||'').toLowerCase().indexOf(ql)!==-1 || (it.desc||'').toLowerCase().indexOf(ql)!==-1 || (it.url||'').toLowerCase().indexOf(ql)!==-1;
    }).slice(0, 12) : [];
    var box = container.querySelector('.static-search-results');
    if(!box){
      box = document.createElement('div');
      box.className = 'static-search-results';
      box.style.cssText = 'margin-top:12px;background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:12px;max-height:360px;overflow-y:auto;text-align:left;';
      container.appendChild(box);
    }
    if(!ql){ box.innerHTML = ''; box.style.display='none'; return; }
    box.style.display = 'block';
    if(!hits.length){
      box.innerHTML = '<p style="margin:0;color:#575760;font-size:14px;">No matching articles or tools found for "'+q.replace(/</g,'&lt;')+'".</p>';
      return;
    }
    box.innerHTML = hits.map(function(h){
      return '<div style="padding:8px 0;border-bottom:1px solid #f0f0f0;"><a href="'+h.url+'" style="font-weight:600;color:#1e73be;text-decoration:none;display:block;">'+h.title+'</a><span style="font-size:13px;color:#575760;">'+(h.desc||'')+'</span></div>';
    }).join('');
  }
  document.addEventListener('DOMContentLoaded', function(){
    var forms = document.querySelectorAll('form[role="search"], form.search-form');
    forms.forEach(function(form){
      form.addEventListener('submit', function(e){
        e.preventDefault();
        var inp = form.querySelector('input[type="search"], input[name="s"]');
        if(!inp) return;
        loadIndex(function(items){ renderResults(form.parentElement || form, inp.value, items); });
      });
    });
  });
})();
